# Event Ticket Booking System

A full-stack TDD kata: a **FastAPI + SQLAlchemy + SQLite** backend (JWT auth, admin/user roles) and a **React + Vite + Tailwind** single-page frontend.

## Features
- Register and log in with JWT authentication; admin and user roles
- Browse upcoming events, and search by name, venue, category, date range and price range
- Book tickets (choose the count), and cancel a booking before the event starts
- Admin panel to add, edit and delete events, and to add seats
- Business rules enforced and tested: unique event code, valid ticket count, no booking of past events, booking record with total price, cancellation rules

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
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
uvicorn app.main:app --reload   # http://localhost:8000 (API docs at /docs)
```
An admin is created on first start: `admin@example.com` / `Admin@123`.
Change it with the `ADMIN_EMAIL` / `ADMIN_PASSWORD` env vars, and set `SECRET_KEY` for real use.
Public registration always creates normal users.

**Frontend** (Node 18+)
```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173
```
The API URL defaults to `http://localhost:8000/api` (override with `VITE_API_URL`).

## Tests
```bash
cd backend
pytest --cov=app --cov-report=term-missing
```
**Test report:** 62 tests passed, 95% coverage (full output in `backend/test-report.txt`).
Tests use a real on-disk SQLite file per test, not an in-memory database.

## API
| Method | Path | Access |
|---|---|---|
| POST | /api/auth/register, /api/auth/login | public |
| GET | /api/events, /api/events/search | logged in |
| POST / PUT / DELETE | /api/events, /api/events/:id | admin |
| POST | /api/events/:id/add-seats | admin |
| POST | /api/events/:id/book | logged in |
| GET | /api/bookings/me | logged in |
| POST | /api/bookings/:id/cancel | booking owner |

Search params: `name, venue, category, date_from, date_to, min_price, max_price`.

**Design notes:** deleting an event that already has bookings is rejected (409) to keep booking history intact. Event times are stored in UTC and sent as ISO strings ending in `Z`.

## Screenshots

### Login
![Login](screenshots/login.png)

### Events
![Events](screenshots/events.png)

### Booking
![Booking](screenshots/booking.png)

### My Bookings
![My Bookings](screenshots/my-bookings.png)

### Admin Panel
![Admin Panel](screenshots/admin.png)

## My AI Usage

**Tools used:** Claude (Anthropic), through the Claude chat interface.

**How I used it:**
- Planned the architecture and chose the stack (FastAPI, SQLAlchemy/SQLite, React, Tailwind).
- Generated most of the backend (routers, services, repositories), the test suite and the React frontend.
- Got help with setup, debugging and running the project locally.

**Why:** Because of the limited time available for this assessment, I relied heavily on AI to build the complete solution quickly.

**Process disclosure:** The tests and the implementation were generated together, so the commit history does not show a strict Red → Green → Refactor cycle, and I did not recreate one artificially. I reviewed the code, ran the full test suite (62 tests passing, 95% coverage) and tested the application manually. Every AI-assisted commit has a `Co-authored-by` trailer.

**Reflection:** AI greatly sped up the boilerplate, the architecture and the test writing. Its limits were that I still had to verify the business rules and fix environment issues myself, and that generating code in bulk weakens the TDD discipline. With more time I would write each test first and implement step by step.

The full AI chat history is in the [`prompts/`](prompts/) folder.