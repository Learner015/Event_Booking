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

## Screenshots
_Add screenshots of the final app here (login, events, booking modal, my bookings, admin)._

## My AI Usage
_Write this yourself, honestly. Required points:_
- **Tools used:** (e.g. Claude, Copilot ...)
- **How I used them:** (e.g. planning, generating boilerplate, writing tests, debugging)
- **Reflection:** how AI changed your workflow, what you checked or changed yourself.

AI chat history is in the `prompts/` folder.
