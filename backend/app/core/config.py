"""Application settings, read from environment variables with dev defaults."""
import os

ENV = os.getenv("ENV", "development")  # set ENV=production when deploying
IS_PRODUCTION = ENV == "production"

DEFAULT_SECRET = "dev-only-secret-change-me-in-production-0123456789"
SECRET_KEY = os.getenv("SECRET_KEY", DEFAULT_SECRET)
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = int(os.getenv("TOKEN_EXPIRE_MINUTES", "60"))  # short-lived access token
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./booking.db")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
BCRYPT_ROUNDS = int(os.getenv("BCRYPT_ROUNDS", "12"))

RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "120"))  # per client IP, all routes
TRUST_PROXY = os.getenv("TRUST_PROXY", "false").lower() == "true"  # only if behind your own reverse proxy
MAX_BODY_BYTES = 1_000_000

# Seeded on startup if missing. Override both in any real deployment.
DEFAULT_ADMIN_PASSWORD = "Admin@123"
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@example.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", DEFAULT_ADMIN_PASSWORD)


def validate_for_production() -> None:
    """Refuse to start in production with insecure defaults."""
    if not IS_PRODUCTION:
        return
    problems = []
    if SECRET_KEY == DEFAULT_SECRET or len(SECRET_KEY) < 32:
        problems.append("SECRET_KEY must be a random value of at least 32 characters")
    if ADMIN_PASSWORD == DEFAULT_ADMIN_PASSWORD:
        problems.append("ADMIN_PASSWORD must be changed from the default")
    if problems:
        raise RuntimeError("Insecure production config: " + "; ".join(problems))
