from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import Event


def _cents(amount: float) -> float:
    return float(Decimal(str(amount)) * 100)


def _like(term: str) -> str:
    """Escape LIKE wildcards so user input is matched literally."""
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


class EventRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, event_id: int) -> Event | None:
        return self.db.get(Event, event_id)

    def get_by_code(self, code: str) -> Event | None:
        return self.db.scalar(select(Event).where(Event.code == code))

    def add(self, event: Event) -> Event:
        self.db.add(event)
        self.db.flush()
        return event

    def delete(self, event: Event) -> None:
        self.db.delete(event)

    def search(
        self,
        now: datetime,
        *,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
    ) -> list[Event]:
        """Upcoming events (date_time > now), narrowed by any given filters."""
        query = select(Event).where(Event.date_time > now)
        if name:
            query = query.where(Event.name.ilike(_like(name), escape="\\"))
        if venue:
            query = query.where(Event.venue.ilike(_like(venue), escape="\\"))
        if category:
            query = query.where(func.lower(Event.category) == category.lower())
        if date_from:
            query = query.where(Event.date_time >= date_from)
        if date_to:
            query = query.where(Event.date_time <= date_to)
        if min_price is not None:
            query = query.where(Event.price_cents >= _cents(min_price))
        if max_price is not None:
            query = query.where(Event.price_cents <= _cents(max_price))
        return list(self.db.scalars(query.order_by(Event.date_time)))

    def list_upcoming(self, now: datetime) -> list[Event]:
        return self.search(now)

    def reserve_seats(self, event_id: int, count: int) -> bool:
        """Atomically take seats. The WHERE clause stops overselling under concurrency."""
        result = self.db.execute(
            update(Event)
            .where(Event.id == event_id, Event.seats_available >= count)
            .values(seats_available=Event.seats_available - count)
        )
        return result.rowcount == 1

    def adjust_seats(self, event_id: int, delta: int) -> None:
        """Atomically add (or remove) seats in SQL: `seats = seats + delta`.

        Doing the arithmetic in the database, not in Python, means two simultaneous
        requests can never overwrite each other's change (no lost updates).
        """
        self.db.execute(
            update(Event).where(Event.id == event_id).values(seats_available=Event.seats_available + delta)
        )
