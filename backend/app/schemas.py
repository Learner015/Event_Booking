"""Request/response schemas (Pydantic)."""
import re
from datetime import datetime, timezone
from typing import Annotated, Any

from app.core.money import has_at_most_two_decimals
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, PlainSerializer, field_validator


def _to_naive_utc(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def _to_iso_z(value: datetime) -> str:
    return value.replace(tzinfo=None).isoformat() + "Z"


# Input: any ISO datetime -> naive UTC. Output: ISO string ending in "Z".
UTCDateTime = Annotated[
    datetime, AfterValidator(_to_naive_utc), PlainSerializer(_to_iso_z, return_type=str, when_used="json")
]

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str
    password: str = Field(min_length=8, max_length=72)

    @field_validator("email")
    @classmethod
    def _valid_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("must be a valid email address")
        return v

    @field_validator("password")
    @classmethod
    def _strong_password(cls, v: str) -> str:
        if not (re.search(r"[A-Za-z]", v) and re.search(r"\d", v)):
            raise ValueError("must contain at least one letter and one number")
        return v


class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class EventIn(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    venue: str = Field(min_length=1, max_length=200)
    category: str = Field(min_length=1, max_length=50)
    date_time: UTCDateTime
    price: float = Field(ge=0, le=1_000_000, allow_inf_nan=False)
    seats_available: int = Field(ge=0, le=1_000_000)


    @field_validator("price")
    @classmethod
    def _two_decimals(cls, v: float) -> float:
        if not has_at_most_two_decimals(v):
            raise ValueError("must have at most 2 decimal places")
        return v


class EventUpdate(EventIn):
    """Update payload. `seats_available` is optional: leaving it out keeps the live seat count,
    so editing details from a stale form can never erase bookings made in the meantime
    (use add-seats to change seats)."""
    seats_available: int | None = Field(default=None, ge=0, le=1_000_000)


class EventOut(EventIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


# `Any` so that bad values (0, -1, 1.5, "abc") reach the service,
# which rejects them with a clear message instead of a generic 422.
class BookRequest(BaseModel):
    tickets: Any


class SeatsRequest(BaseModel):
    seats: Any


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    event_id: int
    event_name: str
    event_date_time: UTCDateTime
    tickets: int
    total_price: float
    booked_at: UTCDateTime
    status: str
