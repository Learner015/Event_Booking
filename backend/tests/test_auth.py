REG = {"name": "Khushi", "email": "k@test.com", "password": "Pass@123"}


def test_register_creates_user(client):
    res = client.post("/api/auth/register", json=REG)
    assert res.status_code == 201
    assert res.json()["email"] == "k@test.com"
    assert res.json()["role"] == "user"


def test_register_never_returns_password(client):
    body = client.post("/api/auth/register", json=REG).json()
    assert "password" not in body and "password_hash" not in body


def test_register_ignores_role_field_so_no_self_made_admins(client):
    res = client.post("/api/auth/register", json={**REG, "role": "admin"})
    assert res.json()["role"] == "user"


def test_register_duplicate_email_rejected(client):
    client.post("/api/auth/register", json=REG)
    res = client.post("/api/auth/register", json=REG)
    assert res.status_code == 409
    assert "already registered" in res.json()["detail"]


def test_register_email_is_case_insensitive(client):
    client.post("/api/auth/register", json=REG)
    res = client.post("/api/auth/register", json={**REG, "email": "K@TEST.com"})
    assert res.status_code == 409


def test_register_rejects_short_password(client):
    res = client.post("/api/auth/register", json={**REG, "password": "123"})
    assert res.status_code == 422


def test_register_rejects_invalid_email(client):
    res = client.post("/api/auth/register", json={**REG, "email": "not-an-email"})
    assert res.status_code == 422


def test_login_returns_token_and_user(client):
    client.post("/api/auth/register", json=REG)
    res = client.post("/api/auth/login", json={"email": "k@test.com", "password": "Pass@123"})
    assert res.status_code == 200
    assert res.json()["access_token"]
    assert res.json()["user"]["name"] == "Khushi"


def test_login_wrong_password(client):
    client.post("/api/auth/register", json=REG)
    res = client.post("/api/auth/login", json={"email": "k@test.com", "password": "wrong-pass"})
    assert res.status_code == 401


def test_login_unknown_user(client):
    res = client.post("/api/auth/login", json={"email": "nobody@test.com", "password": "Pass@123"})
    assert res.status_code == 401


def test_protected_route_without_token(client):
    assert client.get("/api/events").status_code == 401


def test_protected_route_with_garbage_token(client):
    res = client.get("/api/events", headers={"Authorization": "Bearer not.a.token"})
    assert res.status_code == 401
