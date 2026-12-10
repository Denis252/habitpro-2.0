from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.core.config import settings
from app.api.deps import current_user
from app.models import User, Habit, HabitCompletion
from app.schemas.habits import HabitCreate, DashboardOut, HabitOut
from app.services.xp import award_xp

router = APIRouter(prefix="/api/v1")

@router.post("/auth/dev", response_model=dict)
async def dev_auth(telegram_id: int, first_name: str = "Player", db: AsyncSession = Depends(get_db)):
    """Development-only identity helper; disabled unless DEV_AUTH_ENABLED=true."""
    if not settings.dev_auth_enabled:
        raise HTTPException(status_code=404, detail="Not found")
    user = await db.scalar(select(User).where(User.telegram_id == telegram_id))
    if not user:
        user = User(telegram_id=telegram_id, first_name=first_name)
        db.add(user)
        await db.commit()
        await db.refresh(user)
    return {"telegram_id": user.telegram_id, "first_name": user.first_name}

@router.get("/dashboard", response_model=DashboardOut)
async def dashboard(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    habits = (await db.scalars(select(Habit).where(Habit.user_id == user.id, Habit.is_active.is_(True)).order_by(Habit.id))).all()
    today = date.today()
    completed_ids = set((await db.scalars(select(HabitCompletion.habit_id).join(Habit).where(Habit.user_id == user.id, HabitCompletion.completed_on == today))).all())
    items = [HabitOut(id=h.id, title=h.title, emoji=h.emoji, reminder_time=h.reminder_time, completed_today=h.id in completed_ids) for h in habits]
    done = sum(1 for h in items if h.completed_today)
    return DashboardOut(first_name=user.first_name, xp=user.xp, level=1 + user.xp // 100, habits=items, completed_count=done)

@router.post("/habits", response_model=HabitOut, status_code=201)
async def create_habit(payload: HabitCreate, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    count = await db.scalar(select(func.count(Habit.id)).where(Habit.user_id == user.id, Habit.is_active.is_(True)))
    if count >= 3:
        raise HTTPException(status_code=400, detail="Start with up to 3 active habits")
    habit = Habit(user_id=user.id, title=payload.title.strip(), emoji=payload.emoji, reminder_time=payload.reminder_time)
    db.add(habit)
    await db.commit()
    await db.refresh(habit)
    return HabitOut(id=habit.id, title=habit.title, emoji=habit.emoji, reminder_time=habit.reminder_time, completed_today=False)

@router.post("/habits/{habit_id}/complete", response_model=dict)
async def complete_habit(habit_id: int, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    habit = await db.scalar(select(Habit).where(Habit.id == habit_id, Habit.user_id == user.id, Habit.is_active.is_(True)))
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")
    today = date.today()
    existing = await db.scalar(select(HabitCompletion).where(HabitCompletion.habit_id == habit.id, HabitCompletion.completed_on == today))
    if existing:
        return {"completed": True, "xp_awarded": 0, "xp_total": user.xp, "message": "Already completed today"}
    db.add(HabitCompletion(habit_id=habit.id, completed_on=today))
    awarded = await award_xp(db, user, f"habit:{habit.id}:{today.isoformat()}", 10, "Habit completed")
    await db.commit()
    return {"completed": True, "xp_awarded": 10 if awarded else 0, "xp_total": user.xp}
