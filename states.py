from aiogram.fsm.state import State, StatesGroup

class Profile(StatesGroup):
    check_overwrite = State()
    weight = State()
    height = State()
    age = State()
    activity = State()
    city = State()

class FoodLog(StatesGroup):
    waiting_for_name = State()
    waiting_for_grams = State()

class WaterLog(StatesGroup):
    waiting_for_amount = State()

class WorkoutLog(StatesGroup):
    waiting_for_type = State()
    waiting_for_minutes = State()