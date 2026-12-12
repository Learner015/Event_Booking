"""Auth dependencies: who is calling, and are they an admin?"""
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.errors import Forbidden, Unauthorized
from app.models import ROLE_ADMIN, User
from app.repositories.users import UserRepository

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise Unauthorized("Not authenticated")
    payload = decode_access_token(credentials.credentials)
    user = UserRepository(db).get_by_id(int(payload["sub"]))
    if user is None:
        raise Unauthorized("User no longer exists")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    # Role is read from the database, not trusted from the token.
    if user.role != ROLE_ADMIN:
        raise Forbidden("Admin access required")
    return user
