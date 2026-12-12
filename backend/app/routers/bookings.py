from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import BookingOut
from app.services.booking_service import BookingService

router = APIRouter(prefix="/bookings", tags=["bookings"])

BookingId = Annotated[int, Path(ge=1, le=2_147_483_647)]


@router.get("/me", response_model=list[BookingOut])
def my_bookings(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return BookingService(db).my_bookings(user)


@router.post("/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(booking_id: BookingId, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return BookingService(db).cancel(user, booking_id)
