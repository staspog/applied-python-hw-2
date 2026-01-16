import requests
import random
from config import logger, WEATHER_API_KEY
from storage import users

def get_food_info(product_name):
    """API OpenFoodFacts с логированием и Random-фоллбэком."""
    url = f"https://world.openfoodfacts.org/cgi/search.pl?action=process&search_terms={product_name}&json=true&fields=product_name,nutriments&page_size=1&sort_by=unique_scans_n"
    
    logger.info(f"API Request -> OpenFoodFacts: searching '{product_name}'")
    
    try:
        response = requests.get(url, timeout=10)
        logger.info(f"API Response -> Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            products = data.get('products', [])
            if products:
                first = products[0]
                raw_cal = first.get('nutriments', {}).get('energy-kcal_100g', 0)
                try:
                    cal = float(raw_cal)
                except (ValueError, TypeError):
                    cal = 0.0
                
                logger.info(f"API Found -> {first.get('product_name')} ({cal} kcal)")
                return {'name': first.get('product_name', 'Неизвестно'), 'calories': cal, 'is_random': False}
            else:
                logger.info("API -> Product not found in database")
                
    except requests.Timeout:
        logger.error("API Error -> Timeout")
    except Exception as e:
        logger.error(f"API Error -> {e}")

    # Fallback
    logger.warning("Using RANDOM MOCK data")
    random_calories = random.randint(50, 400)
    return {
        'name': f"Mock: {product_name}",
        'calories': random_calories,
        'is_random': True
    }

def get_current_temperature(city):
    if not WEATHER_API_KEY:
        logger.warning("Weather API Key missing, using default 20C")
        return 20
    
    logger.info(f"API Request -> Weather for '{city}'")
    url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric"
    try:
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            temp = r.json()['main']['temp']
            logger.info(f"API Weather -> {temp}C")
            return temp
        else:
            logger.error(f"API Weather Error -> {r.status_code}")
    except Exception as e:
        logger.error(f"API Weather Exception -> {e}")
    return 20

def calculate_goals(user_id):
    u = users[user_id]
    logger.info(f"Calculating goals for User {user_id}")
    
    wg = u['weight'] * 30 + 500 * (u['activity'] // 30)
    temp = get_current_temperature(u['city'])
    if temp > 25: wg += 500
    
    cg = (10 * u['weight']) + (6.25 * u['height']) - (5 * u['age']) + (u['activity'] * 5)
    
    u['water_goal'] = int(wg)
    u['calorie_goal'] = int(cg)
    return temp