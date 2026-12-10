from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import XpLedger, User


async def award_xp(
    db: AsyncSession,
    user: User,
    event_key: str,
    amount: int,
    reason: str,
) -> bool:
    """Award XP once per stable event key, safely across retries and concurrent requests."""
    insert = sqlite_insert if db.get_bind().dialect.name == "sqlite" else pg_insert
    stmt = insert(XpLedger).values(
        user_id=user.id,
        event_key=event_key,
        amount=amount,
        reason=reason,
    )
    stmt = stmt.on_conflict_do_nothing(
        index_elements=[XpLedger.user_id, XpLedger.event_key]
    ).returning(XpLedger.id)

    inserted = (await db.execute(stmt)).scalar_one_or_none()
    if inserted is None:
        return False

    # Atomic database-side increment prevents lost updates from concurrent completions.
    updated_xp = await db.scalar(
        update(User)
        .where(User.id == user.id)
        .values(xp=User.xp + amount)
        .returning(User.xp)
    )
    user.xp = updated_xp
    return True
