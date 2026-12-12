import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core import config

config.BCRYPT_ROUNDS = 4  # fast hashing in tests; must be set before any hashing

from app.core import rate_limit  # noqa: E402
from app.core.database import Base, get_db, make_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402
from tests.helpers import iso  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh_rate_limits():
    rate_limit.reset_all()
    yield
    rate_limit.reset_all()


@pytest.fixture
def session_factory(tmp_path):
    """A fresh on-disk SQLite database per test."""
    engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False)
    engine.dispose()


@pytest.fixture
def client(session_factory):
    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_user(client, session_factory):
    """Register a user (optionally promote to admin) and return auth headers."""

    def _make(email="user@test.com", role="user", name="Test User"):
        client.post("/api/auth/register", json={"name": name, "email": email, "password": "Pass@123"})
        if role != "user":
            with session_factory() as db:
                db.query(User).filter_by(email=email).one().role = role
                db.commit()
        res = client.post("/api/auth/login", json={"email": email, "password": "Pass@123"})
        return {"Authorization": f"Bearer {res.json()['access_token']}"}

    return _make


@pytest.fixture
def admin_headers(make_user):
    return make_user("admin@test.com", role="admin", name="Admin")


@pytest.fixture
def user_headers(make_user):
    return make_user("user@test.com")


@pytest.fixture
def make_event(client, admin_headers):
    """Create an event as admin. Returns the HTTP response."""

    def _make(**overrides):
        payload = {
            "code": "EVT-1", "name": "Rock Night", "venue": "City Arena", "category": "concert",
            "date_time": iso(7), "price": 100, "seats_available": 10,
        }
        payload.update(overrides)
        return client.post("/api/events", json=payload, headers=admin_headers)

    return _make
