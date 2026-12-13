from sqlalchemy.orm import Session

from app.core.clock import utcnow
from app.errors import BadRequest, Forbidden, NotFound
from app.models import STATUS_CANCELLED, STATUS_CONFIRMED, Booking, User
from app.repositories.bookings import BookingRepository
from app.repositories.events import EventRepository
from app.validators import require_positive_int


class BookingService:
    def __init__(self, db: Session):
        self.db = db
        self.events = EventRepository(db)
        self.bookings = BookingRepository(db)

    def book(self, user: User, event_id: int, tickets) -> Booking:
        event = self.events.get(event_id)
        if event is None:
            raise NotFound("Event not found")

        tickets = require_positive_int(tickets, "Number of tickets must be a whole number of at least 1")

        if event.date_time <= utcnow():
            raise BadRequest("This event has already started and cannot be booked")
        if tickets > event.seats_available:
            raise BadRequest(f"Only {event.seats_available} seat(s) available")

        # Atomic decrement guards against two users taking the last seats at once.
        if not self.events.reserve_seats(event.id, tickets):
            self.db.rollback()
            raise BadRequest("Not enough seats available")

        booking = Booking(
            user_id=user.id,
            event_id=event.id,
            tickets=tickets,
            total_cents=event.price_cents * tickets,  # exact: price at booking time x tickets
            booked_at=utcnow(),
            status=STATUS_CONFIRMED,
        )
        self.bookings.add(booking)
        self.db.commit()
        return booking

    def my_bookings(self, user: User) -> list[Booking]:
        return self.bookings.list_for_user(user.id)

    def cancel(self, user: User, booking_id: int) -> Booking:
        booking = self.bookings.get(booking_id)
        if booking is None:
            raise NotFound("Booking not found")
        if booking.user_id != user.id:
            raise Forbidden("You can only cancel your own bookings")
        if booking.status == STATUS_CANCELLED:
            raise BadRequest("Booking is already cancelled")
        if booking.event.date_time <= utcnow():
            raise BadRequest("Cannot cancel a booking after the event has started")

        # Flip the status atomically: if two cancels race, only one wins, so seats return once.
        if not self.bookings.mark_cancelled(booking.id):
            self.db.rollback()
            raise BadRequest("Booking is already cancelled")
        self.events.adjust_seats(booking.event_id, booking.tickets)  # return the seats
        self.db.commit()
        return booking
