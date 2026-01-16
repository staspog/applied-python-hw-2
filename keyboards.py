from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def get_main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="👤 Профиль"), KeyboardButton(text="📊 Прогресс")],
            [KeyboardButton(text="💧 Вода"), KeyboardButton(text="🍔 Еда"), KeyboardButton(text="🏃 Тренировка")]
        ],
        resize_keyboard=True
    )