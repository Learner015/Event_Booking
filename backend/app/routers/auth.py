from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rate_limit import client_ip, login_email_limiter, login_ip_limiter, register_limiter
from app.schemas import LoginRequest, RegisterRequest, TokenOut, UserOut
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    register_limiter.check(client_ip(request))
    return AuthService(db).register(data)


@router.post("/login", response_model=TokenOut)
def login(data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = client_ip(request)
    login_ip_limiter.check(ip)
    login_email_limiter.check(f"{ip}:{data.email.strip().lower()}")  # slows password guessing
    token, user = AuthService(db).login(data)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))
