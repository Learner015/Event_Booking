"""FastAPI entry point. Layers: routers -> services -> repositories -> models."""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core import config
from app.core.database import Base, engine
from app.core.rate_limit import rate_limit_all
from app.errors import AppError
from app.routers import auth, bookings, events
from app.seed import seed_admin


@asynccontextmanager
async def lifespan(_: FastAPI):
    config.validate_for_production()  # refuses to start with default secrets in production
    Base.metadata.create_all(engine)
    seed_admin()
    yield


app = FastAPI(
    title="Event Ticket Booking API",
    lifespan=lifespan,
    # Don't advertise the API surface in production.
    docs_url=None if config.IS_PRODUCTION else "/docs",
    redoc_url=None,
    openapi_url=None if config.IS_PRODUCTION else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    """Reject oversized bodies and add defensive headers to every response."""
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > config.MAX_BODY_BYTES:
        return JSONResponse(status_code=413, content={"detail": "Request body too large"})
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError):
    headers = {"Retry-After": str(exc.retry_after)} if hasattr(exc, "retry_after") else None
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=headers)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError):
    """Turn Pydantic's error list into one readable message the UI can show."""
    err = exc.errors()[0]
    field = ".".join(str(p) for p in err["loc"] if p != "body")
    return JSONResponse(status_code=422, content={"detail": f"{field}: {err['msg']}"})


for router in (auth.router, events.router, bookings.router):
    app.include_router(router, prefix="/api", dependencies=[Depends(rate_limit_all)])
