from pydantic import BaseModel, Field

class HabitCreate(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    emoji: str = Field(default="✨", max_length=8)
    reminder_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")

class HabitOut(BaseModel):
    id: int
    title: str
    emoji: str
    reminder_time: str | None
    completed_today: bool

class DashboardOut(BaseModel):
    first_name: str
    xp: int
    level: int
    habits: list[HabitOut]
    completed_count: int
