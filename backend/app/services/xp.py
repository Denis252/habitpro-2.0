from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import XpLedger, User

async def award_xp(db: AsyncSession, user: User, event_key: str, amount: int, reason: str) -> bool:
    """Award XP once per stable event key. PostgreSQL ON CONFLICT protects retries."""
    stmt = pg_insert(XpLedger).values(user_id=user.id, event_key=event_key, amount=amount, reason=reason)
    stmt = stmt.on_conflict_do_nothing(constraint="uq_xp_event").returning(XpLedger.id)
    inserted = (await db.execute(stmt)).scalar_one_or_none()
    if inserted is None:
        return False
    user.xp += amount
    return True
