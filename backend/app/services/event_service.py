from datetime import date, datetime, time, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.clock import utcnow
from app.core.money import to_cents
from app.errors import BadRequest, Conflict, NotFound
from app.models import Event
from app.repositories.bookings import BookingRepository
from app.repositories.events import EventRepository
from app.schemas import EventIn, EventUpdate
from app.validators import require_positive_int


def _parse_bound(value: str) -> datetime:
    """Turn a search date bound into a naive-UTC datetime.

    - "2026-12-24"            -> that whole UTC day (start for date_from, end for date_to)
    - "2026-12-24T00:00:00+05:30" / "...Z" -> that exact instant, so the UI can send the
      user's *local* day boundaries and filtering matches what they see.
    """
    try:
        if "T" in value:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is not None:
                parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
            return parsed
        return datetime.combine(date.fromisoformat(value), time.min)
    except ValueError:
        raise BadRequest(f"Invalid date '{value}'. Use YYYY-MM-DD or an ISO date-time")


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

    @staticmethod
    def _to_columns(values: dict) -> dict:
        """API price (e.g. 19.99) -> stored integer cents."""
        values["price_cents"] = to_cents(values.pop("price"))
        return values

    def create(self, data: EventIn) -> Event:
        if self.events.get_by_code(data.code):
            raise self._duplicate_code(data.code)
        event = Event(**self._to_columns(data.model_dump()))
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
        changes = self._to_columns(data.model_dump())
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

    def search(self, *, date_from: str | None = None, date_to: str | None = None, **filters) -> list[Event]:
        start = _parse_bound(date_from) if date_from else None
        end = _parse_bound(date_to) if date_to else None
        if end is not None and "T" not in date_to:
            end = datetime.combine(end.date(), time.max)  # date-only upper bound = end of that day
        if start and end and start > end:
            raise BadRequest("date_from must not be after date_to")
        return self.events.search(utcnow(), date_from=start, date_to=end, **filters)

    def add_seats(self, event_id: int, seats) -> Event:
        seats = require_positive_int(seats, "Seats to add must be a whole number of at least 1")
        event = self._get_or_404(event_id)
        self.events.adjust_seats(event.id, seats)  # atomic in SQL, no read-modify-write
        self.db.commit()
        return event  # expired by the commit, so it reloads with the new seat count
