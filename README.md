# Event Ticket Booking System

Full-stack TDD kata: **FastAPI + SQLAlchemy + SQLite** backend (JWT auth, admin/user roles) and a
**React + Vite + Tailwind** single-page frontend.

## Architecture (backend)

```
routers  ->  services  ->  repositories  ->  models / DB
(HTTP)       (business     (SQL only)
              rules)
```
- **routers/** only parse HTTP and call a service.
- **services/** hold every business rule (unique code, ticket count, past events, cancellation).
- **repositories/** are the only place with SQL. Seat reservation is an atomic `UPDATE ... WHERE seats >= n`, so two users cannot oversell the last seats.
- **deps.py** provides `get_current_user` and `require_admin` (role checked against the DB).
- Domain errors (`errors.py`) are turned into JSON `{"detail": "..."}` in `main.py`.

## Run locally

**Backend** (Python 3.11+)
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
uvicorn app.main:app --reload   # http://localhost:8000  (docs at /docs)
```
An admin is created on first start: `admin@example.com` / `Admin@123`.
Change it with the `ADMIN_EMAIL` / `ADMIN_PASSWORD` env vars (and set `SECRET_KEY` for anything real).
Public registration always creates normal users.

**Frontend** (Node 18+)
```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173
```
API URL defaults to `http://localhost:8000/api` (override with `VITE_API_URL`).

## Tests
```bash
cd backend
pytest --cov=app --cov-report=term-missing
```
Latest result: **62 passed, 95% coverage** (see `backend/test-report.txt`).
Tests use a real on-disk SQLite file per test, not an in-memory DB.

## API
| Method | Path | Who |
|---|---|---|
| POST | /api/auth/register, /api/auth/login | public |
| GET | /api/events, /api/events/search | logged in |
| POST / PUT / DELETE | /api/events, /api/events/:id | admin |
| POST | /api/events/:id/add-seats | admin |
| POST | /api/events/:id/book | logged in |
| GET | /api/bookings/me | logged in |
| POST | /api/bookings/:id/cancel | booking owner |

Search params: `name, venue, category, date_from, date_to, min_price, max_price`.

Design notes: deleting an event that already has bookings is rejected (409) to keep booking history intact;
event times are stored as UTC and sent as ISO strings ending in `Z`.

## Security

| Area | What is done |
|---|---|
| Auth | bcrypt password hashing, JWT (HS256, algorithm pinned) with a **60 minute** lifetime, role re-checked against the DB on every admin call |
| Passwords | 8+ characters with a letter and a number; login timing is equalised so unknown emails can't be detected |
| Rate limiting | 120 requests/min per IP overall, 20 logins/min per IP, **5 login attempts per 5 min per IP+email**, 10 sign-ups/hour per IP (429 + `Retry-After`) |
| Input | Pydantic validation, bounded numbers (no overflow/NaN/inf), no negative prices, SQLAlchemy parameterised queries, search wildcards escaped, 1 MB body limit |
| Access control | Admin-only routes return 403 for users; only the owner can cancel a booking; public sign-up can never create an admin |
| Headers / CORS | `nosniff`, `X-Frame-Options: DENY`, `no-store`; CORS limited to configured origins and methods |
| Production guard | With `ENV=production` the app refuses to start on the default `SECRET_KEY` or admin password, and hides `/docs` |

**Before deploying:** set `ENV=production`, a random `SECRET_KEY` (32+ chars), `ADMIN_PASSWORD`, `CORS_ORIGINS`, and `TRUST_PROXY=true` only behind your own reverse proxy. Serve over HTTPS and use PostgreSQL instead of SQLite.
**Known limits:** the rate limiter is in-memory (use Redis with several servers), and the token is kept in `localStorage` (an httpOnly cookie plus CSRF protection would be stronger).

## Screenshots
Refer Screenshot folder for related images.

## My AI Usage
Tools used: Claude (Anthropic), through the Claude chat interface.

How I used it:
- Planned the architecture and chose the stack (FastAPI, SQLAlchemy/SQLite, React, Tailwind).
- Generated most of the backend (routers, services, repositories), the test suite and the React frontend.
- Got help with setup, debugging and running the project locally.

Why: Because of the limited time available for this assessment, I relied heavily on AI to build the complete solution quickly.

Process disclosure: The tests and the implementation were generated together, so the commit history does not show a strict Red → Green → Refactor cycle, and I did not recreate one artificially. I reviewed the code, ran the full test suite (62 tests passing, 95% coverage) and tested the application manually. Every AI-assisted commit has a Co-authored-by trailer.

