from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Booking


class BookingRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, booking_id: int) -> Booking | None:
        return self.db.get(Booking, booking_id)

    def add(self, booking: Booking) -> Booking:
        self.db.add(booking)
        self.db.flush()
        return booking

    def list_for_user(self, user_id: int) -> list[Booking]:
        query = select(Booking).where(Booking.user_id == user_id).order_by(Booking.booked_at.desc(), Booking.id.desc())
        return list(self.db.scalars(query))

    def count_for_event(self, event_id: int) -> int:
        return self.db.scalar(select(func.count()).select_from(Booking).where(Booking.event_id == event_id))
