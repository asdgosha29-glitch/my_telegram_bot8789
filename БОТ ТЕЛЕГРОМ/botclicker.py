import asyncio
import time
import random
import json
import os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command

# ==========================================
#              НАСТРОЙКИ ИГРЫ
# ==========================================
TOKEN = "8363438701:AAFbhy9e1WnIwpQOVnBEH4jVQVolCnBncqg" 
DB_FILE = "users_data.json"

CLICK_COOLDOWN = 3
MIN_CLICK_COIN = 1         
MAX_CLICK_COIN = 17         

EGG_COMMON_PRICE = 50      # Обычное яйцо
EGG_ELITE_PRICE = 200      # Элитное яйцо

START_BOOST_PRICE = 10     
BOOST_STEP = 20            

# Расширенные списки животных
ANIMALS = {
    "common": ["🐶 Пёс", "🐱 Кот", "🐭 Мышонок", "🐹 Хомяк", "🐦 Попугай", "🐰 Кролик"],
    "uncommon": ["🦊 Лисица", "🦝 Енот", "🐸 Лягушка", "🐗 Кабан", "🐨 Коала"],
    "rare": ["🐯 Тигр", "🦁 Лев", "🐼 Панда", "🦓 Зебра", "🐘 Слон"],
    "ultra": ["🐲 Дракон", "🦖 Динозавр", "🦄 Единорог", "🦈 Акула"],
    "legendary": ["👽 Пришелец", "🤖 Меха-Годзилла", "🔱 Посейдон", "👑 Золотой Феникс"]
}
# ==========================================

bot = Bot(token=TOKEN)
dp = Dispatcher()

def load_data():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

users = load_data()

def get_user(user_id):
    uid = str(user_id)
    if uid not in users:
        users[uid] = {"coins": 0, "last_click": 0, "click_power": 1, "boost_price": START_BOOST_PRICE, "pets": []}
    return users[uid]

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "🎮 **Симулятор Кликёра 2.0**\n\n"
        "💰 /click — Заработать\n"
        "🛒 /shop — Магазин\n"
        "📊 /balance — Профиль\n"
    )

@dp.message(Command("click"))
async def cmd_click(message: types.Message):
    user = get_user(message.from_user.id)
    now = time.time()
    if now - user["last_click"] < CLICK_COOLDOWN:
        rem_sec = int(CLICK_COOLDOWN - (now - user["last_click"]))
        await message.answer(f"⏳ Жди {rem_sec // 60} мин. {rem_sec % 60} сек.")
        return
    reward = random.randint(MIN_CLICK_COIN, MAX_CLICK_COIN) * user["click_power"]
    user["coins"] += reward
    user["last_click"] = now
    save_data(users)
    await message.answer(f"💰 +{reward} монет! Баланс: {user['coins']}")

@dp.message(Command("shop"))
async def cmd_shop(message: types.Message):
    u = get_user(message.from_user.id)
    await message.answer(
        f"🛒 **МАГАЗИН**\n\n"
        f"🚀 Буст клика: {u['boost_price']} монет\n"
        f"Купить: /buy_boost\n\n"
        f"🥚 Обычное яйцо: {EGG_COMMON_PRICE} монет\n"
        f"Купить: /buy_egg\n\n"
        f"💎 Элитное яйцо: {EGG_ELITE_PRICE} монет\n"
        f"(Шанс на легенду выше!)\n"
        f"Купить: /buy_elite_egg"
    )

@dp.message(Command("buy_boost"))
async def cmd_boost(message: types.Message):
    user = get_user(message.from_user.id)
    if user["coins"] >= user["boost_price"]:
        user["coins"] -= user["boost_price"]
        user["click_power"] += 1
        user["boost_price"] += BOOST_STEP
        save_data(users)
        await message.answer(f"🔥 Мощность клика: {user['click_power']}!")
    else:
        await message.answer("❌ Нет денег")

# Функция открытия яйца (общая)
async def open_egg(message, price, chances):
    user = get_user(message.from_user.id)
    if user["coins"] < price:
        await message.answer(f"❌ Нужно {price} монет!")
        return
    user["coins"] -= price
    roll = random.random() * 100
    if roll < chances[0]: rarity, pet = "Обычный", random.choice(ANIMALS["common"])
    elif roll < chances[1]: rarity, pet = "Необычный", random.choice(ANIMALS["uncommon"])
    elif roll < chances[2]: rarity, pet = "Редкий", random.choice(ANIMALS["rare"])
    elif roll < chances[3]: rarity, pet = "Ультра", random.choice(ANIMALS["ultra"])
    else: rarity, pet = "ЛЕГЕНДА", random.choice(ANIMALS["legendary"])
    user["pets"].append(f"{pet} ({rarity})")
    save_data(users)
    await message.answer(f"🥚 Бум! Тебе выпал {pet}!\nРедкость: {rarity}")

@dp.message(Command("buy_egg"))
async def cmd_egg_common(message: types.Message):
    # Шансы: 50% обычка, 80% (30) необычка, 95% (15) редкий, 99% (4) ультра, 1% легенда
    await open_egg(message, EGG_COMMON_PRICE, [50, 80, 95, 99])

@dp.message(Command("buy_elite_egg"))
async def cmd_egg_elite(message: types.Message):
    # Шансы: 10% обычка, 40% необычка, 70% редкий, 90% ультра, 10% легенда (в 10 раз выше!)
    await open_egg(message, EGG_ELITE_PRICE, [10, 40, 70, 90])

@dp.message(Command("balance"))
async def cmd_balance(message: types.Message):
    u = get_user(message.from_user.id)
    pets_str = "\n".join(u["pets"][-10:]) # Показываем последние 10 питомцев
    await message.answer(f"💰 Монеты: {u['coins']}\n⚡️ Сила: {u['click_power']}\n🐾 Питомцы (последние):\n{pets_str}")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())