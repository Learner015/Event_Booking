from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.deps import get_current_user, require_admin
from app.models import User
from app.schemas import BookingOut, BookRequest, EventIn, EventOut, EventUpdate, SeatsRequest
from app.services.booking_service import BookingService
from app.services.event_service import EventService

router = APIRouter(prefix="/events", tags=["events"])

# Bounded so absurd ids can't overflow the database.
EventId = Annotated[int, Path(ge=1, le=2_147_483_647)]


@router.post("", response_model=EventOut, status_code=201)
def create_event(data: EventIn, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return EventService(db).create(data)


@router.get("", response_model=list[EventOut])
def list_events(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return EventService(db).list_upcoming()


@router.get("/search", response_model=list[EventOut])
def search_events(
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    date_from: str | None = Query(None, max_length=40),
    date_to: str | None = Query(None, max_length=40),
    min_price: float | None = Query(None, ge=0),
    max_price: float | None = Query(None, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return EventService(db).search(
        name=name, venue=venue, category=category, date_from=date_from,
        date_to=date_to, min_price=min_price, max_price=max_price,
    )


@router.put("/{event_id}", response_model=EventOut)
def update_event(event_id: EventId, data: EventUpdate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return EventService(db).update(event_id, data)


@router.delete("/{event_id}", status_code=204)
def delete_event(event_id: EventId, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    EventService(db).delete(event_id)
    return Response(status_code=204)


@router.post("/{event_id}/book", response_model=BookingOut, status_code=201)
def book_event(event_id: EventId, data: BookRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return BookingService(db).book(user, event_id, data.tickets)


@router.post("/{event_id}/add-seats", response_model=EventOut)
def add_seats(event_id: EventId, data: SeatsRequest, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return EventService(db).add_seats(event_id, data.seats)
