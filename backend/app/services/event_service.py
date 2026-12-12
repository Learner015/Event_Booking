from datetime import date, datetime, time, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.clock import utcnow
from app.errors import BadRequest, Conflict, NotFound
from app.models import Event
from app.repositories.bookings import BookingRepository
from app.repositories.events import EventRepository
from app.schemas import EventIn, EventUpdate
from app.validators import require_positive_int


class EventService:
    def __init__(self, db: Session):
        self.db = db
        self.events = EventRepository(db)
        self.bookings = BookingRepository(db)

    def _get_or_404(self, event_id: int) -> Event:
        event = self.events.get(event_id)
        if event is None:
            raise NotFound("Event not found")
        return event

    @staticmethod
    def _duplicate_code(code: str) -> Conflict:
        return Conflict(f"Event code '{code}' already exists")

    def create(self, data: EventIn) -> Event:
        if self.events.get_by_code(data.code):
            raise self._duplicate_code(data.code)
        event = Event(**data.model_dump())
        try:
            self.events.add(event)
            self.db.commit()
        except IntegrityError:  # two admins racing on the same code
            self.db.rollback()
            raise self._duplicate_code(data.code)
        return event

    def update(self, event_id: int, data: EventUpdate) -> Event:
        event = self._get_or_404(event_id)
        existing = self.events.get_by_code(data.code)
        if existing and existing.id != event.id:
            raise self._duplicate_code(data.code)
        changes = data.model_dump()
        if changes["seats_available"] is None:  # not sent -> keep the live seat count
            del changes["seats_available"]
        for field, value in changes.items():
            setattr(event, field, value)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise self._duplicate_code(data.code)
        return event

    def delete(self, event_id: int) -> None:
        event = self._get_or_404(event_id)
        if self.bookings.count_for_event(event.id) > 0:
            raise Conflict("Cannot delete an event that already has bookings")
        self.events.delete(event)
        self.db.commit()

    def list_upcoming(self) -> list[Event]:
        return self.events.list_upcoming(utcnow())

    def search(self, *, date_from: date | None = None, date_to: date | None = None, **filters) -> list[Event]:
        start = datetime.combine(date_from, time.min) if date_from else None
        # date_to is inclusive, so search up to the start of the next day.
        end = datetime.combine(date_to + timedelta(days=1), time.min) if date_to else None
        return self.events.search(utcnow(), date_from=start, date_to=end, **filters)

    def add_seats(self, event_id: int, seats) -> Event:
        seats = require_positive_int(seats, "Seats to add must be a whole number of at least 1")
        event = self._get_or_404(event_id)
        event.seats_available += seats
        self.db.commit()
        return event
