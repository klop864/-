import os
import asyncio
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# === НАСТРОЙКИ ===
# Токены будут браться из настроек хостинга (Environment Variables)
TOKEN_1 = os.environ.get("TOKEN_1", "ВСТАВЬ_ТОКЕН_1_СЮДА")
TOKEN_2 = os.environ.get("TOKEN_2", "ВСТАВЬ_ТОКЕН_2_СЮДА")
TOKEN_3 = os.environ.get("TOKEN_3", "ВСТАВЬ_ТОКЕН_3_СЮДА")

MAX_MOVES = 20

# === ОБЩЕЕ СОСТОЯНИЕ ИГРЫ (память для всех ботов) ===
game_state = {
    "active": False,
    "chat_id": None,
    "move_count": 0,
    "last_word": "",
    "used_cities": set(),
    "turn_index": 0,
    "bots": [],
}

# Небольшой список городов (можешь дописать свои)
CITIES = [
    "Абакан", "Альметьевск", "Анапа", "Ангарск", "Арзамас", "Армавир", "Архангельск", "Астрахань", "Ачинск",
    "Балашиха", "Барнаул", "Белгород", "Бердск", "Бийск", "Благовещенск", "Братск", "Брянск",
    "Великий Новгород", "Владивосток", "Владимир", "Волгоград", "Вологда", "Воронеж",
    "Грозный", "Губкин",
    "Дербент", "Дзержинск", "Димитровград",
    "Екатеринбург", "Елец",
    "Железногорск", "Жуковский",
    "Златоуст",
    "Иваново", "Ижевск", "Иркутск", "Ишим",
    "Йошкар-Ола",
    "Казань", "Калининград", "Калуга", "Каменск-Уральский", "Кемерово", "Киров", "Кисловодск", "Коломна", "Комсомольск-на-Амуре", "Кострома", "Краснодар", "Красноярск", "Курган", "Курск",
    "Липецк", "Люберцы",
    "Магадан", "Магнитогорск", "Майкоп", "Махачкала", "Мурманск", "Мытищи",
    "Набережные Челны", "Нальчик", "Находка", "Нефтекамск", "Нижневартовск", "Нижний Новгород", "Нижний Тагил", "Новокузнецк", "Новороссийск", "Новосибирск", "Норильск", "Ноябрьск",
    "Обнинск", "Омск", "Оренбург", "Орск",
    "Пенза", "Пермь", "Петрозаводск", "Петропавловск-Камчатский", "Подольск", "Прокопьевск", "Псков", "Пятигорск",
    "Ростов-на-Дону", "Рыбинск", "Рязань",
    "Самара", "Санкт-Петербург", "Саранск", "Саратов", "Севастополь", "Северодвинск", "Смоленск", "Сочи", "Ставрополь", "Старый Оскол", "Стерлитамак", "Сургут", "Сызрань", "Сыктывкар",
    "Таганрог", "Тамбов", "Тверь", "Тольятти", "Томск", "Тула", "Тюмень",
    "Улан-Удэ", "Ульяновск", "Уссурийск", "Уфа",
    "Хабаровск", "Химки",
    "Чебоксары", "Челябинск", "Череповец", "Чита",
    "Шахты",
    "Щёлково",
    "Электросталь", "Энгельс",
    "Южно-Сахалинск",
    "Якутск", "Ярославль"
]

# === ЛОГИКА ИГРЫ ===
async def start_game(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Запускается командой /start_game в группе."""
    if game_state["active"]:
        await update.message.reply_text("Игра уже идёт!")
        return

    chat_id = update.effective_chat.id
    game_state.update({
        "active": True,
        "chat_id": chat_id,
        "move_count": 0,
        "last_word": "",
        "used_cities": set(),
        "turn_index": 0
    })

    await update.message.reply_text("🎮 Игра в города началась! Боты будут ходить по очереди. После 20 ходов выйдут из чата.")

    # Запускаем первого бота (индекс 0)
    await make_move(0)

async def make_move(bot_index: int):
    """Ход бота по индексу."""
    if not game_state["active"]:
        return

    if game_state["move_count"] >= MAX_MOVES:
        await end_game()
        return

    app = game_state["bots"][bot_index]
    bot_info = await app.bot.get_me()
    bot_username = bot_info.username
    chat_id = game_state["chat_id"]

    # Выбираем город
    last_word = game_state["last_word"]
    last_letter = last_word[-1].lower() if last_word else ""

    chosen = None
    for city in CITIES:
        if city in game_state["used_cities"]:
            continue
        if last_letter and city[0].lower() != last_letter:
            continue
        chosen = city
        break

    # Если не нашли — берём любой неиспользованный
    if not chosen:
        for city in CITIES:
            if city not in game_state["used_cities"]:
                chosen = city
                break

    # Если города закончились
    if not chosen:
        await app.bot.send_message(chat_id, f"🤖 @{bot_username}: Я не знаю больше городов. Игра окончена.")
        await end_game()
        return

    # Обновляем состояние
    game_state["used_cities"].add(chosen)
    game_state["last_word"] = chosen
    game_state["move_count"] += 1

    # Отправляем сообщение
    await app.bot.send_message(chat_id, f"🤖 @{bot_username}: {chosen} (ход {game_state['move_count']}/{MAX_MOVES})")

    # Передаём ход следующему боту
    next_index = (bot_index + 1) % len(game_state["bots"])
    game_state["turn_index"] = next_index

    # Небольшая задержка, чтобы не спамить (2 секунды)
    await asyncio.sleep(2)
    await make_move(next_index)

async def end_game():
    """Завершение игры и выход ботов из чата."""
    game_state["active"] = False
    chat_id = game_state["chat_id"]
    if not chat_id:
        return

    for app in game_state["bots"]:
        try:
            bot_info = await app.bot.get_me()
            await app.bot.send_message(chat_id, f"👋 Бот @{bot_info.username} выходит из чата.")
            await app.bot.leave_chat(chat_id)
        except Exception as e:
            logging.error(f"Ошибка при выходе: {e}")

    print("Игра завершена, боты вышли.")

# === ЗАПУСК БОТОВ ===
def main():
    logging.basicConfig(level=logging.INFO)

    # Создаём приложения
    app1 = Application.builder().token(TOKEN_1).build()
    app2 = Application.builder().token(TOKEN_2).build()
    # app3 = Application.builder().token(TOKEN_3).build()

    game_state["bots"] = [app1, app2]

    # Добавляем команду /start_game
    for app in game_state["bots"]:
        app.add_handler(CommandHandler("start_game", start_game))

    # Запускаем polling одновременно для всех
    async def run_all():
        await asyncio.gather(
            app1.initialize(),
            app2.initialize(),
        )
        await asyncio.gather(
            app1.updater.start_polling(),
            app2.updater.start_polling(),
        )
        await app1.wait_closed()

    asyncio.run(run_all())

if __name__ == "__main__":
    main()
