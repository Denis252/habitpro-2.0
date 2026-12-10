from fastapi import Header, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import User
from app.core.db import get_db
from typing import Annotated
from fastapi import Depends

async def current_user(x_telegram_id: Annotated[int | None, Header()] = None, db: AsyncSession = Depends(get_db)) -> User:
    # Development-only identity shim. Production requests must use validated Telegram initData.
    if x_telegram_id is None:
        raise HTTPException(status_code=401, detail="Telegram authentication required")
    user = await db.scalar(select(User).where(User.telegram_id == x_telegram_id))
    if not user:
        raise HTTPException(status_code=401, detail="Complete Telegram authentication first")
    return user
