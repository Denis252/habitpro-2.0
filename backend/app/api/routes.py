from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.core.config import settings
from app.core.db import get_db
from app.models import Habit, HabitCompletion, User
from app.schemas.auth import TelegramAuthRequest, TelegramAuthResponse
from app.schemas.habits import DashboardOut, HabitCreate, HabitOut
from app.security.telegram import create_session_token, validate_telegram_init_data
from app.services.xp import award_xp


router = APIRouter(prefix="/api/v1")


@router.post("/auth/telegram", response_model=TelegramAuthResponse)
async def telegram_auth(payload: TelegramAuthRequest, db: AsyncSession = Depends(get_db)):
    """Verify Telegram's signed Mini App initData and issue a short-lived API session."""
    try:
        telegram_user = validate_telegram_init_data(
            payload.init_data,
            settings.bot_token,
            max_age_seconds=settings.telegram_auth_max_age_seconds,
        )
        access_token = create_session_token(telegram_user["id"])
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from None

    first_name = str(telegram_user.get("first_name") or "Player").strip()[:100] or "Player"
    user = await db.scalar(select(User).where(User.telegram_id == telegram_user["id"]))
    if user is None:
        user = User(telegram_id=telegram_user["id"], first_name=first_name)
        db.add(user)
    else:
        user.first_name = first_name

    await db.commit()
    return TelegramAuthResponse(
        access_token=access_token,
        expires_in=settings.session_ttl_seconds,
        first_name=user.first_name,
    )


@router.get("/dashboard", response_model=DashboardOut)
async def dashboard(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    habits = (
        await db.scalars(
            select(Habit)
            .where(Habit.user_id == user.id, Habit.is_active.is_(True))
            .order_by(Habit.id)
        )
    ).all()
    today = date.today()
    completed_ids = set(
        (
            await db.scalars(
                select(HabitCompletion.habit_id)
                .join(Habit)
                .where(Habit.user_id == user.id, HabitCompletion.completed_on == today)
            )
        ).all()
    )
    items = [
        HabitOut(
            id=habit.id,
            title=habit.title,
            emoji=habit.emoji,
            reminder_time=habit.reminder_time,
            completed_today=habit.id in completed_ids,
        )
        for habit in habits
    ]
    done = sum(1 for habit in items if habit.completed_today)
    return DashboardOut(
        first_name=user.first_name,
        xp=user.xp,
        level=1 + user.xp // 100,
        habits=items,
        completed_count=done,
    )


@router.post("/habits", response_model=HabitOut, status_code=201)
async def create_habit(
    payload: HabitCreate,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    count = await db.scalar(
        select(func.count(Habit.id)).where(
            Habit.user_id == user.id,
            Habit.is_active.is_(True),
        )
    )
    if count >= 3:
        raise HTTPException(status_code=400, detail="Start with up to 3 active habits")

    habit = Habit(
        user_id=user.id,
        title=payload.title.strip(),
        emoji=payload.emoji,
        reminder_time=payload.reminder_time,
    )
    db.add(habit)
    await db.commit()
    await db.refresh(habit)
    return HabitOut(
        id=habit.id,
        title=habit.title,
        emoji=habit.emoji,
        reminder_time=habit.reminder_time,
        completed_today=False,
    )


@router.post("/habits/{habit_id}/complete", response_model=dict)
async def complete_habit(
    habit_id: int,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    habit = await db.scalar(
        select(Habit).where(
            Habit.id == habit_id,
            Habit.user_id == user.id,
            Habit.is_active.is_(True),
        )
    )
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    today = date.today()
    existing = await db.scalar(
        select(HabitCompletion).where(
            HabitCompletion.habit_id == habit.id,
            HabitCompletion.completed_on == today,
        )
    )
    if existing:
        return {
            "completed": True,
            "xp_awarded": 0,
            "xp_total": user.xp,
            "message": "Already completed today",
        }

    db.add(HabitCompletion(habit_id=habit.id, completed_on=today))
    awarded = await award_xp(
        db,
        user,
        f"habit:{habit.id}:{today.isoformat()}",
        10,
        "Habit completed",
    )
    await db.commit()
    return {
        "completed": True,
        "xp_awarded": 10 if awarded else 0,
        "xp_total": user.xp,
    }
