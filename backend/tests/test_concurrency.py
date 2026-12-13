"""Concurrency tests: many threads hit the (real, on-disk) database at the same moment."""
import threading
from concurrent.futures import ThreadPoolExecutor

from app.errors import AppError
from app.models import Booking, Event, User
from app.services.booking_service import BookingService
from app.services.event_service import EventService


def _in_parallel(session_factory, count, action):
    """Run action(db, i) in `count` threads released together; return results or raised AppErrors."""
    barrier = threading.Barrier(count)

    def worker(i):
        with session_factory() as db:
            barrier.wait()
            try:
                return action(db, i)
            except AppError as exc:
                return exc

    with ThreadPoolExecutor(max_workers=count) as pool:
        return list(pool.map(worker, range(count)))


def _seats(session_factory, event_id):
    with session_factory() as db:
        return db.get(Event, event_id).seats_available


def _user_id(session_factory, email="user@test.com"):
    with session_factory() as db:
        return db.query(User).filter_by(email=email).one().id


def test_concurrent_bookings_never_oversell(client, session_factory, user_headers, make_event):
    event_id = make_event(seats_available=5).json()["id"]
    uid = _user_id(session_factory)

    results = _in_parallel(session_factory, 20, lambda db, i: BookingService(db).book(db.get(User, uid), event_id, 1))

    assert len([r for r in results if not isinstance(r, AppError)]) == 5  # exactly the seats that existed
    assert _seats(session_factory, event_id) == 0
    with session_factory() as db:
        assert db.query(Booking).count() == 5


def test_concurrent_add_seats_loses_no_updates(client, session_factory, admin_headers, make_event):
    event_id = make_event(seats_available=10).json()["id"]

    _in_parallel(session_factory, 30, lambda db, i: EventService(db).add_seats(event_id, 1))

    assert _seats(session_factory, event_id) == 40


def test_concurrent_cancel_returns_seats_only_once(client, session_factory, user_headers, make_event):
    event_id = make_event(seats_available=10).json()["id"]
    booking_id = client.post(f"/api/events/{event_id}/book", json={"tickets": 4}, headers=user_headers).json()["id"]
    uid = _user_id(session_factory)

    results = _in_parallel(session_factory, 10, lambda db, i: BookingService(db).cancel(db.get(User, uid), booking_id))

    assert len([r for r in results if not isinstance(r, AppError)]) == 1  # only one cancel wins
    assert _seats(session_factory, event_id) == 10  # 4 tickets returned once, not 10 times
