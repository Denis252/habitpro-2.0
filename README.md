# HabitPro 2.0

Game-inspired habit tracker delivered through a Telegram bot and Telegram Mini App.

## Product principles
- Start with 1–3 habits; keep the daily loop lightweight.
- Missed days never cause punishment or lost progress. Make returning easy.
- XP is awarded through an idempotent ledger, so retries cannot double-award rewards.
- Telegram bot handles onboarding and reminders; the Mini App is the main dashboard.
- Monetization is intentionally out of scope for this version.

## Stack
- Python 3.12, FastAPI, aiogram 3, SQLAlchemy 2 async, PostgreSQL, Redis
- React + TypeScript + Vite
- Docker Compose, Pytest, GitHub Actions

## Local setup
1. Copy the example environment: `cp .env.example .env`.
2. Set `BOT_TOKEN` to the token from BotFather.
3. Generate a unique session-signing secret, for example: `openssl rand -hex 32`, and set it as `APP_SECRET`.
4. Set `WEBAPP_URL` and `CORS_ORIGINS` to the Mini App URL you actually use. Telegram Mini Apps require HTTPS outside local development.
5. Start the API and Mini App: `docker compose up --build`.
6. Start the Telegram bot in its optional Compose profile: `docker compose --profile bot up --build`.

- API health: http://localhost:8000/health
- API docs: http://localhost:8000/docs
- Local Vite app: http://localhost:5173 (Telegram authentication itself requires opening the app through Telegram).

## Authentication
- The Mini App sends the raw `Telegram.WebApp.initData` string to `POST /api/v1/auth/telegram`.
- The backend verifies Telegram's HMAC signature and the `auth_date` freshness window using `BOT_TOKEN`.
- The backend returns a short-lived signed bearer session. Protected API endpoints require `Authorization: Bearer <token>`; client-supplied Telegram ID headers are not trusted.
- The development identity endpoint has been removed. Do not expose `BOT_TOKEN` or `APP_SECRET` to the frontend.

## API
- `GET /health`
- `POST /api/v1/auth/telegram` — verify Telegram initData and issue a session
- `GET /api/v1/dashboard` — profile, habits, today's progress and XP
- `POST /api/v1/habits` — create a habit
- `POST /api/v1/habits/{habit_id}/complete` — complete today's habit

## Tests
Run backend tests from the backend directory: `cd backend && pytest -q`.
Build the Mini App from the frontend directory: `cd frontend && npm install && npm run build`.

## Production checklist
- Use HTTPS and configure the exact Mini App origin in `CORS_ORIGINS`.
- Use strong, unique values for `BOT_TOKEN`, `APP_SECRET`, and PostgreSQL credentials.
- Configure a production database and add Alembic migrations before schema changes.
- Review logging, rate limits, backups, monitoring and token revocation strategy.
