"""Create the first admin account on startup (public registration can't create admins)."""
from app.core import config
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import ROLE_ADMIN, User
from app.repositories.users import UserRepository


def seed_admin() -> None:
    with SessionLocal() as db:
        repo = UserRepository(db)
        if repo.get_by_email(config.ADMIN_EMAIL):
            return
        repo.add(User(name="Admin", email=config.ADMIN_EMAIL,
                      password_hash=hash_password(config.ADMIN_PASSWORD), role=ROLE_ADMIN))
        db.commit()
