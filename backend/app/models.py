"""Database models."""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.clock import utcnow
from app.core.money import from_cents
from app.core.database import Base

ROLE_USER = "user"
ROLE_ADMIN = "admin"
STATUS_CONFIRMED = "confirmed"
STATUS_CANCELLED = "cancelled"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default=ROLE_USER)


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    venue: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(50), index=True)
    date_time: Mapped[datetime] = mapped_column(DateTime, index=True)  # naive UTC
    price_cents: Mapped[int] = mapped_column(Integer)  # money is stored as integer cents
    seats_available: Mapped[int] = mapped_column(Integer)

    @property
    def price(self) -> float:
        return from_cents(self.price_cents)


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"), index=True)
    tickets: Mapped[int] = mapped_column(Integer)
    total_cents: Mapped[int] = mapped_column(Integer)  # price at booking time x tickets
    booked_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    status: Mapped[str] = mapped_column(String(20), default=STATUS_CONFIRMED)

    event: Mapped[Event] = relationship()

    @property
    def total_price(self) -> float:
        return from_cents(self.total_cents)

    @property
    def event_name(self) -> str:
        return self.event.name

    @property
    def event_date_time(self):
        return self.event.date_time
