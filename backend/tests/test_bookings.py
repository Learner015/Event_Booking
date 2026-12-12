from datetime import timedelta

import pytest

from app.core.clock import utcnow
from app.models import Event
from tests.helpers import iso


def _book(client, headers, event_id, tickets):
    return client.post(f"/api/events/{event_id}/book", json={"tickets": tickets}, headers=headers)


def _seats(client, headers, event_id):
    return next(e["seats_available"] for e in client.get("/api/events", headers=headers).json() if e["id"] == event_id)


# ---------- booking: happy path ----------
def test_book_reduces_seats_and_stores_record(client, user_headers, make_event):
    event_id = make_event(price=100, seats_available=10).json()["id"]
    res = _book(client, user_headers, event_id, 3)
    assert res.status_code == 201
    body = res.json()
    assert body["tickets"] == 3
    assert body["total_price"] == 300
    assert body["status"] == "confirmed"
    assert body["booked_at"].endswith("Z")
    assert body["event_name"] == "Rock Night"
    assert _seats(client, user_headers, event_id) == 7


def test_total_price_uses_price_at_time_of_booking(client, admin_headers, user_headers, make_event):
    event = make_event(price=100).json()
    _book(client, user_headers, event["id"], 2)
    client.put(f"/api/events/{event['id']}", json={**event, "price": 999}, headers=admin_headers)
    booking = client.get("/api/bookings/me", headers=user_headers).json()[0]
    assert booking["total_price"] == 200


def test_can_book_exactly_all_remaining_seats(client, user_headers, make_event):
    event_id = make_event(seats_available=4).json()["id"]
    assert _book(client, user_headers, event_id, 4).status_code == 201
    assert _seats(client, user_headers, event_id) == 0


# ---------- booking: ticket count rule ----------
@pytest.mark.parametrize("bad", [0, -1, 1.5, "2", "abc", None, True])
def test_invalid_ticket_count_rejected_and_seats_unchanged(client, user_headers, make_event, bad):
    event_id = make_event(seats_available=10).json()["id"]
    res = _book(client, user_headers, event_id, bad)
    assert res.status_code == 400
    assert "whole number" in res.json()["detail"]
    assert _seats(client, user_headers, event_id) == 10
    assert client.get("/api/bookings/me", headers=user_headers).json() == []


def test_cannot_book_more_than_available(client, user_headers, make_event):
    event_id = make_event(seats_available=3).json()["id"]
    res = _book(client, user_headers, event_id, 4)
    assert res.status_code == 400
    assert "3 seat" in res.json()["detail"]
    assert _seats(client, user_headers, event_id) == 3


def test_cannot_book_sold_out_event(client, user_headers, make_event):
    event_id = make_event(seats_available=0).json()["id"]
    assert _book(client, user_headers, event_id, 1).status_code == 400


# ---------- booking: past events / auth / missing ----------
def test_cannot_book_past_event(client, user_headers, make_event):
    event_id = make_event(date_time=iso(-1)).json()["id"]
    res = _book(client, user_headers, event_id, 1)
    assert res.status_code == 400
    assert "already started" in res.json()["detail"]


def test_booking_requires_login(client, make_event):
    event_id = make_event().json()["id"]
    assert client.post(f"/api/events/{event_id}/book", json={"tickets": 1}).status_code == 401


def test_booking_unknown_event(client, user_headers):
    assert _book(client, user_headers, 999, 1).status_code == 404


# ---------- my bookings ----------
def test_my_bookings_lists_only_own_bookings(client, make_user, make_event):
    mine, theirs = make_user("me@test.com"), make_user("them@test.com")
    event_id = make_event().json()["id"]
    _book(client, mine, event_id, 1)
    _book(client, theirs, event_id, 2)
    bookings = client.get("/api/bookings/me", headers=mine).json()
    assert len(bookings) == 1 and bookings[0]["tickets"] == 1


def test_my_bookings_requires_login(client):
    assert client.get("/api/bookings/me").status_code == 401


# ---------- cancellation ----------
def test_cancel_marks_cancelled_and_returns_seats(client, user_headers, make_event):
    event_id = make_event(seats_available=10).json()["id"]
    booking_id = _book(client, user_headers, event_id, 4).json()["id"]
    assert _seats(client, user_headers, event_id) == 6
    res = client.post(f"/api/bookings/{booking_id}/cancel", headers=user_headers)
    assert res.status_code == 200 and res.json()["status"] == "cancelled"
    assert _seats(client, user_headers, event_id) == 10


def test_cannot_cancel_twice(client, user_headers, make_event):
    event_id = make_event(seats_available=10).json()["id"]
    booking_id = _book(client, user_headers, event_id, 2).json()["id"]
    client.post(f"/api/bookings/{booking_id}/cancel", headers=user_headers)
    res = client.post(f"/api/bookings/{booking_id}/cancel", headers=user_headers)
    assert res.status_code == 400 and "already cancelled" in res.json()["detail"]
    assert _seats(client, user_headers, event_id) == 10  # seats not returned twice


def test_only_owner_can_cancel(client, make_user, make_event):
    owner, other = make_user("owner@test.com"), make_user("other@test.com")
    event_id = make_event(seats_available=10).json()["id"]
    booking_id = _book(client, owner, event_id, 2).json()["id"]
    res = client.post(f"/api/bookings/{booking_id}/cancel", headers=other)
    assert res.status_code == 403
    assert _seats(client, owner, event_id) == 8


def test_admin_cannot_cancel_someone_elses_booking(client, admin_headers, user_headers, make_event):
    event_id = make_event().json()["id"]
    booking_id = _book(client, user_headers, event_id, 1).json()["id"]
    assert client.post(f"/api/bookings/{booking_id}/cancel", headers=admin_headers).status_code == 403


def test_cannot_cancel_after_event_started(client, session_factory, user_headers, make_event):
    event_id = make_event(seats_available=10).json()["id"]
    booking_id = _book(client, user_headers, event_id, 2).json()["id"]
    with session_factory() as db:  # time passes: the event has now started
        db.get(Event, event_id).date_time = utcnow() - timedelta(hours=1)
        db.commit()
    res = client.post(f"/api/bookings/{booking_id}/cancel", headers=user_headers)
    assert res.status_code == 400 and "started" in res.json()["detail"]
    status = client.get("/api/bookings/me", headers=user_headers).json()[0]["status"]
    assert status == "confirmed"


def test_cancel_unknown_booking(client, user_headers):
    assert client.post("/api/bookings/999/cancel", headers=user_headers).status_code == 404
