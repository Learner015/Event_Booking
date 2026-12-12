from sqlalchemy.orm import Session

from app.core.security import burn_password_check, create_access_token, hash_password, verify_password
from app.errors import Conflict, Unauthorized
from app.models import ROLE_USER, User
from app.repositories.users import UserRepository
from app.schemas import LoginRequest, RegisterRequest


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)

    def register(self, data: RegisterRequest) -> User:
        """Public registration always creates a normal user, never an admin."""
        if self.users.get_by_email(data.email):
            raise Conflict("Email is already registered")
        user = User(name=data.name, email=data.email, password_hash=hash_password(data.password), role=ROLE_USER)
        self.users.add(user)
        self.db.commit()
        return user

    def login(self, data: LoginRequest) -> tuple[str, User]:
        user = self.users.get_by_email(data.email.strip().lower())
        if user is None:
            burn_password_check(data.password)
            raise Unauthorized("Invalid email or password")
        if not verify_password(data.password, user.password_hash):
            raise Unauthorized("Invalid email or password")
        return create_access_token(user.id, user.role), user
