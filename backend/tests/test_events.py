from datetime import datetime, timedelta, timezone

from tests.helpers import iso


# ---------- create / roles ----------
def test_admin_can_create_event(make_event):
    res = make_event()
    assert res.status_code == 201
    body = res.json()
    assert body["id"] and body["code"] == "EVT-1" and body["seats_available"] == 10


def test_normal_user_cannot_create_event(client, user_headers):
    payload = {"code": "X", "name": "n", "venue": "v", "category": "sports",
               "date_time": iso(3), "price": 5, "seats_available": 5}
    assert client.post("/api/events", json=payload, headers=user_headers).status_code == 403


def test_create_requires_login(client):
    assert client.post("/api/events", json={}).status_code == 401


def test_create_rejects_negative_price(make_event):
    assert make_event(price=-1).status_code == 422


def test_duplicate_event_code_rejected_with_clear_error(make_event):
    make_event(code="DUP")
    res = make_event(code="DUP", name="Other")
    assert res.status_code == 409
    assert res.json()["detail"] == "Event code 'DUP' already exists"


# ---------- update ----------
def test_admin_can_update_event(client, admin_headers, make_event):
    event = make_event().json()
    payload = {**event, "name": "Renamed", "price": 250}
    res = client.put(f"/api/events/{event['id']}", json=payload, headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["name"] == "Renamed" and res.json()["price"] == 250


def test_update_without_seats_keeps_live_seat_count(client, admin_headers, user_headers, make_event):
    event = make_event(seats_available=10).json()
    client.post(f"/api/events/{event['id']}/book", json={"tickets": 3}, headers=user_headers)
    stale = {k: v for k, v in event.items() if k not in ("id", "seats_available")}  # form opened before the booking
    res = client.put(f"/api/events/{event['id']}", json={**stale, "name": "Renamed"}, headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["name"] == "Renamed" and res.json()["seats_available"] == 7


def test_update_with_seats_still_sets_them(client, admin_headers, make_event):
    event = make_event(seats_available=10).json()
    res = client.put(f"/api/events/{event['id']}", json={**event, "seats_available": 25}, headers=admin_headers)
    assert res.json()["seats_available"] == 25


def test_update_keeping_own_code_is_allowed(client, admin_headers, make_event):
    event = make_event(code="SAME").json()
    res = client.put(f"/api/events/{event['id']}", json=event, headers=admin_headers)
    assert res.status_code == 200


def test_update_to_another_events_code_rejected(client, admin_headers, make_event):
    make_event(code="A")
    second = make_event(code="B").json()
    res = client.put(f"/api/events/{second['id']}", json={**second, "code": "A"}, headers=admin_headers)
    assert res.status_code == 409


def test_update_missing_event_404(client, admin_headers, make_event):
    event = make_event().json()
    assert client.put("/api/events/999", json=event, headers=admin_headers).status_code == 404


def test_normal_user_cannot_update(client, user_headers, make_event):
    event = make_event().json()
    assert client.put(f"/api/events/{event['id']}", json=event, headers=user_headers).status_code == 403


# ---------- delete ----------
def test_admin_can_delete_event(client, admin_headers, make_event):
    event_id = make_event().json()["id"]
    assert client.delete(f"/api/events/{event_id}", headers=admin_headers).status_code == 204
    assert client.get("/api/events", headers=admin_headers).json() == []


def test_normal_user_cannot_delete(client, user_headers, make_event):
    event_id = make_event().json()["id"]
    assert client.delete(f"/api/events/{event_id}", headers=user_headers).status_code == 403


def test_cannot_delete_event_with_bookings(client, admin_headers, user_headers, make_event):
    event_id = make_event().json()["id"]
    client.post(f"/api/events/{event_id}/book", json={"tickets": 1}, headers=user_headers)
    res = client.delete(f"/api/events/{event_id}", headers=admin_headers)
    assert res.status_code == 409


# ---------- list ----------
def test_list_returns_only_upcoming_events(client, user_headers, make_event):
    make_event(code="FUTURE", date_time=iso(3))
    make_event(code="PAST", date_time=iso(-3))
    codes = [e["code"] for e in client.get("/api/events", headers=user_headers).json()]
    assert codes == ["FUTURE"]


def test_list_is_sorted_by_date(client, user_headers, make_event):
    make_event(code="LATER", date_time=iso(10))
    make_event(code="SOONER", date_time=iso(2))
    codes = [e["code"] for e in client.get("/api/events", headers=user_headers).json()]
    assert codes == ["SOONER", "LATER"]


def test_event_datetime_is_returned_as_utc_z(client, user_headers, make_event):
    make_event()
    assert client.get("/api/events", headers=user_headers).json()[0]["date_time"].endswith("Z")


# ---------- search ----------
def _search(client, headers, **params):
    res = client.get("/api/events/search", params=params, headers=headers)
    assert res.status_code == 200
    return [e["code"] for e in res.json()]


def test_search_by_name(client, user_headers, make_event):
    make_event(code="A", name="Jazz Evening")
    make_event(code="B", name="Tech Summit")
    assert _search(client, user_headers, name="jazz") == ["A"]


def test_search_by_venue(client, user_headers, make_event):
    make_event(code="A", venue="Grand Hall")
    make_event(code="B", venue="Open Park")
    assert _search(client, user_headers, venue="park") == ["B"]


def test_search_by_category(client, user_headers, make_event):
    make_event(code="A", category="concert")
    make_event(code="B", category="sports")
    assert _search(client, user_headers, category="sports") == ["B"]


def test_search_by_price_range(client, user_headers, make_event):
    make_event(code="CHEAP", price=50)
    make_event(code="MID", price=150)
    make_event(code="PRICEY", price=500)
    assert _search(client, user_headers, min_price=100, max_price=200) == ["MID"]


def test_search_by_date_range(client, user_headers, make_event):
    make_event(code="SOON", date_time=iso(5))
    make_event(code="FAR", date_time=iso(20))
    now = datetime.now(timezone.utc)
    assert _search(client, user_headers, date_to=(now + timedelta(days=10)).date().isoformat()) == ["SOON"]
    assert _search(client, user_headers, date_from=(now + timedelta(days=15)).date().isoformat()) == ["FAR"]


def test_search_combines_filters(client, user_headers, make_event):
    make_event(code="A", category="concert", price=100)
    make_event(code="B", category="concert", price=900)
    assert _search(client, user_headers, category="concert", max_price=200) == ["A"]


def test_search_without_filters_returns_all_upcoming(client, user_headers, make_event):
    make_event(code="A")
    make_event(code="B")
    assert sorted(_search(client, user_headers)) == ["A", "B"]


# ---------- add seats ----------
def test_admin_can_add_seats(client, admin_headers, make_event):
    event_id = make_event(seats_available=10).json()["id"]
    res = client.post(f"/api/events/{event_id}/add-seats", json={"seats": 50}, headers=admin_headers)
    assert res.status_code == 200 and res.json()["seats_available"] == 60


def test_normal_user_cannot_add_seats(client, user_headers, make_event):
    event_id = make_event().json()["id"]
    res = client.post(f"/api/events/{event_id}/add-seats", json={"seats": 5}, headers=user_headers)
    assert res.status_code == 403


def test_add_seats_rejects_invalid_numbers(client, admin_headers, make_event):
    event_id = make_event(seats_available=10).json()["id"]
    for bad in (0, -5, 2.5, "ten", None, True):
        res = client.post(f"/api/events/{event_id}/add-seats", json={"seats": bad}, headers=admin_headers)
        assert res.status_code == 400, bad
    seats = client.get("/api/events", headers=admin_headers).json()[0]["seats_available"]
    assert seats == 10


def test_add_seats_unknown_event(client, admin_headers):
    res = client.post("/api/events/999/add-seats", json={"seats": 5}, headers=admin_headers)
    assert res.status_code == 404


# ---------- search: date bounds & time zones ----------
def test_search_with_exact_instant_bounds(client, user_headers, make_event):
    make_event(code="A", date_time=iso(5))
    before, after = iso(4), iso(6)
    assert _search(client, user_headers, date_from=before, date_to=after) == ["A"]
    assert _search(client, user_headers, date_from=after) == []
    assert _search(client, user_headers, date_to=before) == []


def test_search_uses_the_users_local_day_not_utc(client, user_headers, make_event):
    # 2026-12-23 22:00 UTC is already 2026-12-24 03:30 in India (+05:30).
    day = datetime.now(timezone.utc) + timedelta(days=40)
    event_utc = day.replace(hour=22, minute=0, second=0, microsecond=0)
    make_event(code="LATE", date_time=event_utc.isoformat())
    local_next = (event_utc + timedelta(hours=5, minutes=30)).date()
    ist = timezone(timedelta(hours=5, minutes=30))

    def local_day(d, end=False):
        t = datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=ist) if end else datetime(d.year, d.month, d.day, tzinfo=ist)
        return t.isoformat()

    assert _search(client, user_headers, date_from=local_day(local_next), date_to=local_day(local_next, True)) == ["LATE"]
    prev = local_next - timedelta(days=1)
    assert _search(client, user_headers, date_from=local_day(prev), date_to=local_day(prev, True)) == []


def test_search_single_day_with_date_only_values(client, user_headers, make_event):
    make_event(code="A", date_time=iso(5))
    day = (datetime.now(timezone.utc) + timedelta(days=5)).date().isoformat()
    assert _search(client, user_headers, date_from=day, date_to=day) == ["A"]


def test_search_rejects_bad_or_reversed_dates(client, user_headers):
    assert client.get("/api/events/search", params={"date_from": "not-a-date"}, headers=user_headers).status_code == 400
    res = client.get("/api/events/search", params={"date_from": "2030-01-10", "date_to": "2030-01-01"}, headers=user_headers)
    assert res.status_code == 400
