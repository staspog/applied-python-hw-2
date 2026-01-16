import asyncio
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN, logger
from handlers import router
from middlewares import LoggingAndAntiFloodMiddleware

async def main():
    logger.info("Bot is starting...")
    
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    
    dp.update.outer_middleware(LoggingAndAntiFloodMiddleware())
    
    dp.include_router(router)
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())