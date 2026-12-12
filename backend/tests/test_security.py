import pytest

from app.core import config, rate_limit
from tests.helpers import iso

REG = {"name": "Khushi", "email": "k@test.com", "password": "Pass@123"}


# ---------- passwords ----------
@pytest.mark.parametrize("pw", ["short1", "onlyletters", "12345678"])
def test_weak_passwords_rejected(client, pw):
    assert client.post("/api/auth/register", json={**REG, "password": pw}).status_code == 422


# ---------- rate limiting ----------
def test_login_is_throttled_per_email(client):
    client.post("/api/auth/register", json=REG)
    bad = {"email": "k@test.com", "password": "wrong-pass1"}
    for _ in range(5):
        assert client.post("/api/auth/login", json=bad).status_code == 401
    res = client.post("/api/auth/login", json=bad)
    assert res.status_code == 429
    assert int(res.headers["Retry-After"]) > 0


def test_throttle_blocks_even_the_right_password(client):
    client.post("/api/auth/register", json=REG)
    for _ in range(5):
        client.post("/api/auth/login", json={"email": "k@test.com", "password": "wrong-pass1"})
    good = client.post("/api/auth/login", json={"email": "k@test.com", "password": "Pass@123"})
    assert good.status_code == 429


def test_registration_is_throttled(client):
    codes = [
        client.post("/api/auth/register", json={**REG, "email": f"u{i}@test.com"}).status_code
        for i in range(11)
    ]
    assert codes[:10] == [201] * 10 and codes[10] == 429


def test_global_rate_limit(client, user_headers, monkeypatch):
    monkeypatch.setattr(rate_limit.global_limiter, "limit", 3)
    rate_limit.global_limiter.reset()
    codes = [client.get("/api/events", headers=user_headers).status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]


# ---------- input hardening ----------
def test_negative_price_filters_rejected(client, user_headers):
    assert client.get("/api/events/search", params={"min_price": -1}, headers=user_headers).status_code == 422
    assert client.get("/api/events/search", params={"max_price": -5}, headers=user_headers).status_code == 422


def test_search_wildcards_are_matched_literally(client, user_headers, make_event):
    make_event(name="Rock Night")
    res = client.get("/api/events/search", params={"name": "%"}, headers=user_headers)
    assert res.json() == []


def test_huge_seat_numbers_rejected_not_crashing(client, admin_headers, make_event):
    event_id = make_event().json()["id"]
    res = client.post(f"/api/events/{event_id}/add-seats", json={"seats": 10**30}, headers=admin_headers)
    assert res.status_code == 400


def test_huge_ids_rejected(client, user_headers):
    assert client.post(f"/api/bookings/{10**30}/cancel", headers=user_headers).status_code == 422


def test_event_price_and_seats_are_bounded(make_event):
    assert make_event(price=10**9).status_code == 422
    assert make_event(seats_available=10**9).status_code == 422


def test_oversized_body_rejected(client):
    res = client.post("/api/auth/login", content=b"x" * (config.MAX_BODY_BYTES + 1),
                      headers={"Content-Type": "application/json"})
    assert res.status_code == 413


# ---------- headers / config ----------
def test_security_headers_present(client):
    res = client.get("/api/events")
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert res.headers["Cache-Control"] == "no-store"


def test_production_refuses_default_secrets(monkeypatch):
    monkeypatch.setattr(config, "IS_PRODUCTION", True)
    with pytest.raises(RuntimeError):
        config.validate_for_production()


def test_production_accepts_real_secrets(monkeypatch):
    monkeypatch.setattr(config, "IS_PRODUCTION", True)
    monkeypatch.setattr(config, "SECRET_KEY", "x" * 40)
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "A-Real-Passw0rd")
    config.validate_for_production()  # no error


def test_token_lifetime_is_short():
    assert config.TOKEN_EXPIRE_MINUTES <= 60
