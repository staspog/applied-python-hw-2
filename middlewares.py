from aiogram import BaseMiddleware, types
from config import logger
from storage import processing_users

class LoggingAndAntiFloodMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        # Работаем только с сообщениями (Message)
        if isinstance(event, types.Message):
            user_id = event.from_user.id
            username = event.from_user.username or "NoUsername"
            text = event.text or "<NotText>"
            
            # Логируем входящее событие
            logger.info(f"[User {user_id} | @{username}] Sent message: '{text}'")

            # Проверка на спам
            if user_id in processing_users:
                logger.warning(f"[User {user_id}] Spam block triggered")
                await event.answer("⏳ Подожди, я еще обрабатываю прошлый запрос...")
                return
            
            processing_users.add(user_id)
            try:
                # Передаем управление хендлеру
                return await handler(event, data)
            finally:
                processing_users.remove(user_id)
        else:
            return await handler(event, data)