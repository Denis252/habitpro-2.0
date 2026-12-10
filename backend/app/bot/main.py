import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from app.core.config import settings

async def main():
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN is required to start the Telegram bot")
    bot = Bot(settings.bot_token)
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def start(message: Message):
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Open HabitPro", web_app=WebAppInfo(url=settings.webapp_url))]])
        await message.answer("Welcome to HabitPro! 🌱\n\nBuild your routine one small win at a time. Missing a day is okay — just come back.", reply_markup=keyboard)

    @dp.message(Command("today"))
    async def today(message: Message):
        await message.answer("Your next small win is waiting. Open the HabitPro Mini App to check off today's habits. ✨")

    @dp.message(F.text)
    async def fallback(message: Message):
        await message.answer("I'm here to help you build habits gently. Use /today or open HabitPro from /start.")

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
