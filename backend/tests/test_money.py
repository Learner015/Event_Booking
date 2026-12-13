"""Money must be exact: stored as integer cents, never as a binary float."""
from app.models import Booking, Event


def test_price_with_more_than_two_decimals_is_rejected(make_event):
    assert make_event(price=19.999).status_code == 422


def test_price_is_stored_as_integer_cents(session_factory, make_event):
    make_event(price=19.99)
    with session_factory() as db:
        assert db.query(Event).one().price_cents == 1999


def test_total_is_exact_for_awkward_prices(client, session_factory, user_headers, make_event):
    event_id = make_event(price=0.1, seats_available=100).json()["id"]
    body = client.post(f"/api/events/{event_id}/book", json={"tickets": 3}, headers=user_headers).json()
    assert body["total_price"] == 0.3
    with session_factory() as db:
        assert db.query(Booking).one().total_cents == 30


def test_price_filter_is_exact_to_the_cent(client, user_headers, make_event):
    make_event(code="A", price=0.3)

    def search(**p):
        return [e["code"] for e in client.get("/api/events/search", params=p, headers=user_headers).json()]

    assert search(min_price=0.3) == ["A"] and search(max_price=0.3) == ["A"] and search(max_price=0.29) == []
