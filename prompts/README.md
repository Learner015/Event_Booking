I built the project through many conversational steps. This single prompt was written afterwards to summarise the final specification:

Build a full-stack "Event Ticket Booking System" as a TDD kata. Work test-first (write failing tests,
then the code) and keep each step small.

BACKEND: Python FastAPI + SQLAlchemy 2 + SQLite file DB (never in-memory), JWT auth (PyJWT, 60-min
tokens), bcrypt (direct, not passlib). Layers: routers -> services -> repositories -> models.
Domain errors (AppError subclasses) become {"detail": "..."} JSON; Pydantic 422 errors are flattened
into one readable string.
Models: User(name, unique lowercase email, password_hash, role user|admin); Event(unique code, name,
venue, category, date_time stored as naive UTC, price_cents INTEGER, seats_available);
Booking(user, event, tickets, total_cents, booked_at, status confirmed|cancelled).
Money is integer cents, at most 2 decimals; API shows price/total_price as numbers.
Datetimes are returned as ISO strings ending in "Z".
Endpoints (all under /api, all except auth need a Bearer token):
 POST /auth/register (always role user; password 8-72 chars with a letter and a digit), POST /auth/login
 (returns access_token and user). POST/PUT/DELETE /events (admin only), GET /events (upcoming only,
 sorted by date), GET /events/search (name, venue, category, date_from, date_to, min_price,
 max_price; date bounds accept YYYY-MM-DD or an exact ISO date-time so the UI can send the user's
 local day boundaries; prices >= 0; escape LIKE wildcards). POST /events/{id}/book {"tickets": n},
 POST /events/{id}/add-seats {"seats": n} (admin), GET /bookings/me, POST /bookings/{id}/cancel.
Business rules: unique event code (409, clear message, also on update); tickets must be an integer
>= 1 (reject 0, negatives, 1.5, "2", true, null) and <= seats available, with seats unchanged on
failure; past events cannot be booked; booking stores user, event, tickets, total (price at booking
time x tickets), booked_at, status; only the owner can cancel (403), only before the event starts,
never twice; cancelling returns the seats. PUT on an event keeps the live seat count unless
seats_available is sent. Deleting an event that has bookings returns 409.
Concurrency: seat changes are single atomic SQL statements (reserve: UPDATE ... WHERE seats >= n;
add/return seats: seats = seats + n; cancel flips status confirmed->cancelled in one UPDATE and only
the winner returns the seats).
Security: role is checked against the DB; global rate limit 120/min per IP, 20 logins/min per IP,
5 logins per 5 min per IP+email, 10 registrations/hour per IP (429 + Retry-After); login timing
equalised for unknown emails; bounded numbers (price/seats <= 1,000,000, ids <= 2^31-1); 1 MB body
limit; headers nosniff, X-Frame-Options DENY, Cache-Control no-store; CORS limited to configured
origins/methods; with ENV=production refuse to start on default SECRET_KEY/admin password and hide
/docs; seed an admin (admin@example.com / Admin@123) on startup.
Backend tests (pytest, real on-disk SQLite per test, fixtures for admin/user headers and events,
rate limits reset between tests): auth, events (CRUD, roles, search incl. time zones), bookings and
cancellation, security, money, and thread-based concurrency tests (parallel bookings never oversell,
parallel add-seats loses no updates, parallel double-cancel returns seats once). Aim for 95% coverage.

FRONTEND: React 19 + Vite + Tailwind 4 SPA with react-router. AuthContext (token + user in
localStorage, axios interceptor adds the token, a 401 logs out). Pages: Login, Register, Events
(search form for name, venue, category, from/to date, min/max price; date and category apply
instantly, no negative prices; cards with a Book button that is disabled and labelled when sold out
or started), Book modal (ticket count, live total), My Bookings (Cancel only when confirmed and
the event has not started), Admin (add/edit/delete events, "+ Seats"; edit does not send seats;
styled in-app dialogs and toasts instead of alert/confirm/prompt). Protected and admin-only
routes. Responsive, clean indigo design. Frontend tests with Vitest + Testing Library (event card
states, route guards, login error handling, input helpers).
