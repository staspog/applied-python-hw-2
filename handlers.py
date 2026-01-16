import io
import matplotlib.pyplot as plt
from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, BufferedInputFile

from config import logger
from storage import users
from states import Profile, FoodLog, WaterLog, WorkoutLog
from keyboards import get_main_keyboard
from utils import get_food_info, calculate_goals

router = Router()

@router.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "Привет! Я помогу следить за водой и калориями.\nНажми '👤 Профиль' для настройки.",
        reply_markup=get_main_keyboard()
    )

@router.message(F.text == "👤 Профиль")
@router.message(Command("set_profile"))
async def start_profile(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if user_id in users:
        current_user = users[user_id]
        await message.answer(
            f"📜 У тебя уже есть профиль:\n"
            f"Вес: {current_user['weight']} кг, Город: {current_user['city']}\n\n"
            f"Хочешь изменить данные?",
            reply_markup=ReplyKeyboardMarkup(
                keyboard=[
                    [KeyboardButton(text="Да, изменить"), KeyboardButton(text="Нет, оставить")]
                ],
                resize_keyboard=True,
                one_time_keyboard=True
            )
        )
        await state.set_state(Profile.check_overwrite)
    else:
        await message.answer("Давай настроим профиль.\nВведи вес (кг):", reply_markup=types.ReplyKeyboardRemove())
        await state.set_state(Profile.weight)

@router.message(Profile.check_overwrite)
async def process_overwrite_decision(message: types.Message, state: FSMContext):
    if message.text == "Да, изменить":
        await message.answer("Хорошо, вводи новые данные.\nВведи вес (кг):", reply_markup=types.ReplyKeyboardRemove())
        await state.set_state(Profile.weight)
    else:
        await message.answer("Отлично, используем старый профиль.", reply_markup=get_main_keyboard())
        await state.clear()

@router.message(Profile.weight)
async def process_weight(message: types.Message, state: FSMContext):
    try:
        await state.update_data(weight=float(message.text))
        await message.answer("Введи рост (см):")
        await state.set_state(Profile.height)
    except: await message.answer("Введи число.")

@router.message(Profile.height)
async def process_height(message: types.Message, state: FSMContext):
    try:
        await state.update_data(height=float(message.text))
        await message.answer("Введи возраст:")
        await state.set_state(Profile.age)
    except: await message.answer("Введи число.")

@router.message(Profile.age)
async def process_age(message: types.Message, state: FSMContext):
    try:
        await state.update_data(age=int(message.text))
        await message.answer("Сколько минут активности в день?")
        await state.set_state(Profile.activity)
    except: await message.answer("Введи целое число.")

@router.message(Profile.activity)
async def process_activity(message: types.Message, state: FSMContext):
    try:
        await state.update_data(activity=int(message.text))
        await message.answer("Твой город (на английском)?")
        await state.set_state(Profile.city)
    except: await message.answer("Введи целое число.")

@router.message(Profile.city)
async def process_city(message: types.Message, state: FSMContext):
    data = await state.get_data()
    uid = message.from_user.id
    users[uid] = {
        **data, "city": message.text,
        "water_goal": 0, "calorie_goal": 0,
        "logged_water": 0, "logged_calories": 0, "burned_calories": 0
    }
    logger.info(f"User {uid} completed profile setup. City: {message.text}")
    
    temp = calculate_goals(uid)
    u = users[uid]
    await message.answer(
        f"✅ Профиль готов!\n🌡 {message.text}: {temp}°C\n💧 Цель воды: {u['water_goal']} мл\n🔥 Цель калорий: {u['calorie_goal']} ккал",
        reply_markup=get_main_keyboard()
    )
    await state.clear()


@router.message(F.text == "💧 Вода")
async def start_water(message: types.Message, state: FSMContext):
    if message.from_user.id not in users:
        await message.answer("Сначала заполни профиль!")
        return
    await message.answer("Сколько мл выпито?")
    await state.set_state(WaterLog.waiting_for_amount)

@router.message(WaterLog.waiting_for_amount)
async def process_water(message: types.Message, state: FSMContext):
    try:
        amount = int(message.text)
        uid = message.from_user.id
        users[uid]['logged_water'] += amount
        rem = max(0, users[uid]['water_goal'] - users[uid]['logged_water'])
        
        logger.info(f"User {uid} logged water: {amount}ml")
        
        await message.answer(f"💧 Записано: {amount} мл.\nОсталось: {rem} мл.", reply_markup=get_main_keyboard())
        await state.clear()
    except:
        await message.answer("Введи число.")


@router.message(F.text == "🍔 Еда")
async def start_food(message: types.Message, state: FSMContext):
    if message.from_user.id not in users:
        await message.answer("Сначала заполни профиль!")
        return
    await message.answer("Введи название продукта:")
    await state.set_state(FoodLog.waiting_for_name)

@router.message(FoodLog.waiting_for_name)
async def process_food_name(message: types.Message, state: FSMContext):
    await message.answer("🔍 Ищу в базе, подождите...")
    
    info = get_food_info(message.text)
    
    await state.update_data(cal=info['calories'], name=info['name'])
    
    msg_text = f"🍽 {info['name']} — {info['calories']} ккал на 100 г."
    if info['is_random']:
        msg_text = f"⚠️ API недоступен/не нашел. Тестовый режим: {info['calories']} ккал."
    
    await message.answer(msg_text + "\nСколько грамм съели?")
    await state.set_state(FoodLog.waiting_for_grams)

@router.message(FoodLog.waiting_for_grams)
async def process_food_grams(message: types.Message, state: FSMContext):
    try:
        grams = float(message.text)
        data = await state.get_data()
        total = (grams / 100) * data['cal']
        uid = message.from_user.id
        users[uid]['logged_calories'] += total
        
        logger.info(f"User {uid} logged food: {data['name']} ({grams}g) -> {total} kcal")
        
        await message.answer(f"✅ Записано: {total:.0f} ккал.", reply_markup=get_main_keyboard())
        await state.clear()
    except:
        await message.answer("Введи число.")

# --- HANDLERS: ТРЕНИРОВКА ---

@router.message(F.text == "🏃 Тренировка")
async def start_workout(message: types.Message, state: FSMContext):
    if message.from_user.id not in users:
        await message.answer("Сначала заполни профиль!")
        return
    await message.answer("Какой вид тренировки?")
    await state.set_state(WorkoutLog.waiting_for_type)

@router.message(WorkoutLog.waiting_for_type)
async def workout_type(message: types.Message, state: FSMContext):
    await state.update_data(w_type=message.text)
    await message.answer("Сколько минут длилась?")
    await state.set_state(WorkoutLog.waiting_for_minutes)

@router.message(WorkoutLog.waiting_for_minutes)
async def workout_mins(message: types.Message, state: FSMContext):
    try:
        mins = int(message.text)
        burned = mins * 10
        uid = message.from_user.id
        users[uid]['burned_calories'] += burned
        add_water = (mins // 30) * 200
        users[uid]['water_goal'] += add_water
        
        logger.info(f"User {uid} logged workout: {mins} min -> burned {burned} kcal")
        
        await message.answer(
            f"💪 Тренировка записана!\n🔥 Сожжено: {burned} ккал\n💧 Добавлено к цели воды: {add_water} мл",
            reply_markup=get_main_keyboard()
        )
        await state.clear()
    except:
        await message.answer("Введи число.")

# --- ПРОГРЕСС ---

@router.message(F.text == "📊 Прогресс")
@router.message(Command("check_progress"))
async def check_progress(message: types.Message):
    uid = message.from_user.id
    if uid not in users:
        await message.answer("Нет данных.")
        return
    
    logger.info(f"User {uid} requested progress check")
    
    u = users[uid]
    water_done = u['logged_water']
    water_goal = u['water_goal']
    cal_in = u['logged_calories']
    cal_burn = u['burned_calories']
    cal_goal = u['calorie_goal']
    cal_balance = cal_in - cal_burn
    
    await message.answer(
        f"📊 Твой прогресс\n\n"
        f"💧 Вода {water_done} / {water_goal} мл\n"
        f"🔥 Калории {cal_in:.0f} - {cal_burn} = {cal_balance:.0f} / {cal_goal} ккал"
    )
    
    try:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 5))
        ax1.bar(["Выпито", "Цель"], [water_done, water_goal], color=['blue', 'lightblue'])
        ax1.set_title("Вода (мл)")
        ax2.bar(["Баланс", "Цель"], [cal_balance, cal_goal], color=['orange', 'lightgray'])
        ax2.set_title("Калории (ккал)")
        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format='png')
        buf.seek(0)
        plt.close(fig)
        photo = BufferedInputFile(buf.getvalue(), filename="progress.png")
        await message.answer_photo(photo)
    except Exception as e:
        logger.error(f"Graph error: {e}")