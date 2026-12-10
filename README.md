# HabitPro 2.0

Game-inspired habit tracker delivered through a Telegram bot and Telegram Mini App.

## Product principles
- Start with 1–3 habits; keep the daily loop lightweight.
- Missed days never cause punishment or lost progress. Make returning easy.
- XP is awarded through an idempotent ledger, so retries cannot double-award rewards.
- Telegram bot handles onboarding, reminders and quick actions; the Mini App is the main dashboard.
- Monetization is intentionally out of scope for this version.

## Stack
- Python 3.12, FastAPI, aiogram 3, SQLAlchemy 2 async, PostgreSQL, Redis
- React + TypeScript + Vite
- Docker Compose, Pytest, GitHub Actions

## Quick start
1. `cp .env.example .env` and set `BOT_TOKEN` and `TELEGRAM_BOT_USERNAME`.
2. `docker compose up --build`
3. API docs: http://localhost:8000/docs
4. Mini App: http://localhost:5173

The API currently uses `Base.metadata.create_all` for a convenient development bootstrap. Before production, add Alembic migrations, configure HTTPS and trusted Mini App origins, set a strong `APP_SECRET`, and review Telegram init-data validation and operational monitoring.

## API
- `GET /health`
- `POST /api/v1/auth/dev` — local development identity helper (not for public deployment)
- `GET /api/v1/dashboard` — profile, habits, today's progress and XP
- `POST /api/v1/habits` — create a habit
- `POST /api/v1/habits/{habit_id}/complete` — complete today's habit (idempotent)

The current UI is a front-end prototype with local state. Wire it to the API and implement Telegram WebApp initData HMAC validation before public deployment.

## Tests
`docker compose run --rm api pytest`
