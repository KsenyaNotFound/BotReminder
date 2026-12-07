import asyncio
import json
import logging
import os
from pathlib import Path
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

TOKEN = os.environ.get("BOT_TOKEN")
if not TOKEN:
    raise SystemExit("Set the BOT_TOKEN environment variable.")

DATA_FILE = Path(os.environ.get("BOT_DATA_FILE", "birthdays.json"))

WEEKDAYS = {
    "1": "Понедельник",
    "2": "Вторник",
    "3": "Среда",
    "4": "Четверг",
    "5": "Пятница",
    "6": "Суббота",
    "7": "Воскресенье",
}
WEEKDAY_PROMPT = "📅 Выбери день недели:\n" + "\n".join(
    f"{number} — {day}" for number, day in WEEKDAYS.items()
)


logging.basicConfig(
    level=logging.INFO
)
class AddReminder(StatesGroup):

    title = State()

    repeat = State()

    date = State()

    time = State()

    month_day = State()
    weekday = State()

    description = State()
class EditReminder(StatesGroup):

    choose_field = State()

    new_value = State()
bot = Bot(TOKEN)
dp = Dispatcher(
    storage=MemoryStorage()
)

def load_data():

    if not DATA_FILE.exists():

        return {}
    try:

        with open(
            DATA_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)
    except Exception:

        return {}
    
def save_data(data):
    with open(
        DATA_FILE,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=4
        )

def normalize_repeat(value):
    """
    Старый формат:
    True  -> yearly
    False -> once
    Новый:
    once
    hourly
    daily
    weekly
    monthly
    yearly
    """
    if value is True:
        return "yearly"
    if value is False:
        return "once"
    return value

def migrate_data():
    reminders = load_data()
    changed = False
    for rid, info in reminders.items():
        old = info.get(
            "repeat"
        )
        new = normalize_repeat(
            old
        )
        if old != new:

            info["repeat"] = new

            changed = True
        if "created_at" not in info:

            info["created_at"] = (
                datetime.now()
                .isoformat()
            )

            changed = True
        if "last_sent" not in info:

            info["last_sent"] = ""

            changed = True
    if changed:

        save_data(
            reminders
        )

COMMANDS_TEXT = (
    "Команды:\n"
    "/start — открыть приветствие\n"
    "/helpR — показать все команды\n"
    "/add — создать напоминание\n"
    "/list — список напоминаний\n"
    "/edit ID — изменить напоминание\n"
    "/delete ID — удалить напоминание"
)


@dp.message(Command("start"))
async def start(message: Message):
    migrate_data()
    await message.answer(f"🎂 Бот напоминаний\n\n{COMMANDS_TEXT}")


@dp.message(Command("helpR"))
async def show_help(message: Message):
    await message.answer(COMMANDS_TEXT)


@dp.message(Command("add"))
async def add_start(
    message: Message,
    state: FSMContext
):
    await state.clear()
    await state.set_state(
        AddReminder.title
    )
    await message.answer(
        "📝 Напишите название напоминания:"
    )

@dp.message(AddReminder.title)
async def add_title(
    message: Message,
    state: FSMContext
):
    await state.update_data(
        title=message.text
    )
    await state.set_state(
        AddReminder.repeat
    )
    await message.answer(
        "🔁 Как часто напоминать?\n\n"

        "1 — Один раз\n"

        "2 — Каждый час\n"

        "3 — Каждый день\n"

        "4 — Каждый месяц\n"

        "5 — Каждый год\n"
        "6 — Каждую неделю"
    )
    #Повтор напоминания
@dp.message(AddReminder.repeat)
async def add_repeat(
    message: Message,
    state: FSMContext
):
    repeats = {

        "1": "once",

        "2": "hourly",

        "3": "daily",

        "4": "monthly",

        "5": "yearly",
        "6": "weekly"

    }
    if message.text not in repeats:
        await message.answer(
            "❌ Выбери цифру:\n\n"

            "1 — Один раз\n"

            "2 — Каждый час\n"

            "3 — Каждый день\n"

            "4 — Каждый месяц\n"

            "5 — Каждый год\n"
            "6 — Каждую неделю"
        )
        return
    repeat = repeats[
        message.text
    ]
    await state.update_data(
        repeat=repeat
    )
        # Каждый час
    if repeat == "hourly":

        await state.set_state(
            AddReminder.description
        )
        await message.answer(
            "💬 Добавить описание?\n"
            "Напишите текст или -"
        )
        return
    # Каждый день
    if repeat == "daily":
        await state.set_state(
            AddReminder.time
        )
        await message.answer(
            "⏰ Во сколько каждый день напоминать?\n"
            "Например: 09:00"
        )
        return
    if repeat == "weekly":
        await state.set_state(AddReminder.weekday)
        await message.answer(WEEKDAY_PROMPT)
        return
    # Месяц
    if repeat == "monthly":
        await state.set_state(
            AddReminder.month_day
        )
        await message.answer(
            "📅 Какого числа каждого месяца?\n\n"
            "Например:\n"
            "15"
        )
        return
    # Год или один раз

    if repeat in [
        "once",
        "yearly"
    ]:
        await state.set_state(
            AddReminder.date
        )
        await message.answer(
            "📅 Напишите дату:\n"
            "Формат: ДД.ММ\n\n"
            "Например:\n"
            "25.07"
        )
        return
    
@dp.message(AddReminder.weekday)
async def add_weekday(message: Message, state: FSMContext):
    if message.text not in WEEKDAYS:
        await message.answer(WEEKDAY_PROMPT)
        return

    await state.update_data(weekday=message.text)
    await state.set_state(AddReminder.time)
    await message.answer("⏰ Во сколько напоминать?\nНапример: 09:00")


@dp.message(AddReminder.month_day)
async def add_month_day(
    message: Message,
    state: FSMContext
):
    try:
        day = int(
            message.text
        )
        if day < 1 or day > 31:

            raise ValueError
    except:
        await message.answer(
            "❌ Введите число от 1 до 31"
        )
        return
    await state.update_data(
        month_day=day
    )
    await state.set_state(
        AddReminder.time
    )
    await message.answer(
        "⏰ Во сколько напоминать?\n"
        "Например: 09:00"
    )

@dp.message(AddReminder.date)
async def add_date(
    message: Message,
    state: FSMContext
):
    try:
        datetime.strptime(
            message.text,
            "%d.%m"
        )
    except:
        await message.answer(
            "❌ Неверная дата.\n"
            "Пример: 25.07"
        )
        return
    await state.update_data(
        date=message.text
    )
    await state.set_state(
        AddReminder.time
    )
    await message.answer(
        "⏰ Во сколько напоминать?\n"
        "Например: 09:00"
    )

@dp.message(AddReminder.time)
async def add_time(
    message: Message,
    state: FSMContext
):
    try:
        datetime.strptime(
            message.text,
            "%H:%M"
        )
    except:
        await message.answer(
            "❌ Неверное время.\n"
            "Пример: 09:00"
        )
        return
    await state.update_data(
        time=message.text
    )
    await state.set_state(
        AddReminder.description
    )
    await message.answer(
        "💬 Добавить описание?\n"
        "Напишите текст или -"
    )

@dp.message(AddReminder.description)
async def add_description(
    message: Message,
    state: FSMContext
):
    data = await state.get_data()
    description = message.text
    if description == "-":
        description = ""
    reminders = load_data()
    new_id = "1"
    if reminders:
        new_id = str(
            max(
                map(
                    int,
                    reminders.keys()
                )
            )
            + 1
        )
    now = datetime.now()
    reminders[new_id] = {
        "title":
            data["title"],
        "repeat":
            data["repeat"],
        "chat_id":
            message.chat.id,
        "date":
            data.get("date", ""),
        "month_day":
            data.get("month_day", ""),
        "weekday": data.get("weekday"),
        "time":
            data.get("time", ""),
        "description":
            description,
        "created_at":
            now.isoformat(),
        "last_sent":
            ""
    }
    save_data(
        reminders
    )
    await state.clear()
    await message.answer(
        "✅ Напоминание создано!\n\n"
        f"🆔 {new_id}\n"
        f"🎂 {data['title']}\n"
        f"🔁 {data['repeat']}"
    )

@dp.message(Command("list"))
async def list_reminders(
    message: Message
):
    reminders = load_data()
    text = (
        "🎂 Напоминания в этом чате:\n\n"
    )
    found = False
    repeat_names = {
        "once": "Один раз",
        "hourly": "Каждый час",
        "daily": "Каждый день",
        "monthly": "Каждый месяц",
        "yearly": "Каждый год",
        "weekly": "Каждую неделю"
    }
    for rid, info in reminders.items():
        if info["chat_id"] != message.chat.id:
            continue
        found = True
        repeat = normalize_repeat(
            info.get("repeat")
        )
        text += (
            f"🆔 {rid}\n"
            f"🎂 {info['title']}\n"
            f"🔁 {repeat_names.get(repeat, repeat)}\n"
        )
        if info.get("date"):
            text += (
                f"📅 {info['date']}\n"
            )
        if info.get("month_day"):
            text += (
                f"📅 {info['month_day']} число месяца\n"
            )
        if repeat == "weekly" and info.get("weekday") in WEEKDAYS:
            text += f"📅 {WEEKDAYS[info['weekday']]}\n"
        if info.get("time"):
            text += (
                f"⏰ {info['time']}\n"
            )
        if info.get("description"):

            text += (
                f"💬 {info['description']}\n"
            )
        text += "\n"
    if not found:
        await message.answer(
            "📭 В этом чате нет напоминаний."
        )
        return
    await message.answer(
        text
    )

    #команда удаления напоминания
@dp.message(Command("delete"))
async def delete_reminder(
    message: Message
):
    args = message.text.split()
    if len(args) < 2:
        await message.answer(
            "Пример:\n"
            "/delete 1"
        )
        return
    reminder_id = args[1]
    reminders = load_data()
    if reminder_id not in reminders:
        await message.answer(
            "❌ Такого ID нет."
        )
        return
    if reminders[reminder_id]["chat_id"] != message.chat.id:
        await message.answer(
            "❌ Это не ваше напоминание." #на случай если человек попытается удалить чужое напоминание в чате
        )
        return
    del reminders[reminder_id]
    save_data(
        reminders
    )
    await message.answer(
        "🗑 Напоминание удалено."
    )

    # функция редактирования напоминания
@dp.message(Command("edit"))
async def edit_start(
    message: Message,
    state: FSMContext
):
    args = message.text.split()
    if len(args) < 2:
        await message.answer(
            "Пример:\n"
            "/edit 1"
        )
        return
    reminder_id = args[1]
    reminders = load_data()
    if reminder_id not in reminders:
        await message.answer(
            "❌ Такого ID нет."
        )
        return
    reminder = reminders[reminder_id]
    if reminder["chat_id"] != message.chat.id:
        await message.answer(
            "❌ Это не ваше напоминание."
        )
        return
    await state.update_data(
        edit_id=reminder_id,
        edit_weekly=reminder["repeat"] == "weekly"
    )
    await state.set_state(
        EditReminder.choose_field
    )
    date_label = "День недели" if reminder["repeat"] == "weekly" else "Дату"
    await message.answer(
        "✏️ Что изменить?\n\n"
        "1 — Название\n"
        "2 — Повторение\n"
        f"3 — {date_label}\n"
        "4 — Время\n"
        "5 — Описание"
    )

@dp.message(EditReminder.choose_field)
async def edit_choose(
    message: Message,
    state: FSMContext
):
    if message.text not in [
        "1",
        "2",
        "3",
        "4",
        "5"
    ]:
        await message.answer(
            "Выбери цифру от 1 до 5."
        )
        return
    await state.update_data(
        field=message.text
    )
    await state.set_state(
        EditReminder.new_value
    )
    data = await state.get_data()
    questions = {
        "1":
        "🎂 Новое название:",
        "2":
        "🔁 Новое повторение:\n\n"
        "1 — Один раз\n"
        "2 — Каждый час\n"
        "3 — Каждый день\n"
        "4 — Каждый месяц\n"
        "5 — Каждый год",
        "3":
        WEEKDAY_PROMPT if data.get("edit_weekly") else "📅 Новая дата ДД.ММ:",
        "4":
        "⏰ Новое время:",
        "5":
        "💬 Новое описание или -"
    }
    await message.answer(
        questions[
            message.text
        ]
    )

@dp.message(EditReminder.new_value)
async def edit_save(
    message: Message,
    state: FSMContext
):
    data = await state.get_data()
    reminder_id = data["edit_id"]
    field = data["field"]
    reminders = load_data()
    reminder = reminders[reminder_id]
    if field == "1":
        reminder["title"] = message.text
    elif field == "2":
        repeats = {
            "1": "once",
            "2": "hourly",
            "3": "daily",
            "4": "monthly",
            "5": "yearly"
        }
        if message.text not in repeats:
            await message.answer(
                "Выбери цифру от 1 до 5."
            )
            return
        reminder["repeat"] = repeats[
            message.text
        ]
    elif field == "3" and reminder["repeat"] == "weekly":
        if message.text not in WEEKDAYS:
            await message.answer(WEEKDAY_PROMPT)
            return
        reminder["weekday"] = message.text
    elif field == "3":
        try:
            datetime.strptime(
                message.text,
                "%d.%m"
            )
        except:
            await message.answer(
                "❌ Неверная дата."
            )
            return
        reminder["date"] = message.text
    elif field == "4":
        try:
            datetime.strptime(
                message.text,
                "%H:%M"
            )
        except:
            await message.answer(
                "❌ Неверное время."
            )
            return
        reminder["time"] = message.text
    elif field == "5":
        reminder["description"] = (
            ""
            if message.text == "-"
            else message.text
        )
    reminder["last_sent"] = ""
    save_data(
        reminders
    )
    await state.clear()
    await message.answer(
        "✅ Напоминание изменено!"
    )

    #проверка времени для напоминания 
async def reminder_checker():
    while True:
        now = datetime.now()
        reminders = load_data()
        changed = False
        for rid, info in list(reminders.items()):
            repeat = normalize_repeat(
                info.get("repeat")
            )
            last_sent = info.get(
                "last_sent"
            )
            if last_sent:
                last_time = datetime.fromisoformat(
                    last_sent
                )
            else:
                last_time = None
            should_send = False
            if repeat == "hourly":
                if (
                    not last_time
                    and info.get("created_at")
                ):
                    last_time = datetime.fromisoformat(
                        info["created_at"]
                    )
                if now - last_time >= timedelta(hours=1):

                    should_send = True
            elif repeat == "daily":
                if (
                    not last_time
                    and info.get("created_at")
                ):
                    last_time = datetime.fromisoformat(
                        info["created_at"]
                    )
                if now - last_time >= timedelta(days=1):
                    should_send = True
            elif repeat == "weekly":
                if info.get("weekday") != str(now.isoweekday()):
                    continue
                if last_time and last_time.date() == now.date():
                    continue
                event_time = datetime.strptime(info["time"], "%H:%M").time()
                should_send = now.time() >= event_time
            elif repeat == "monthly":
                if (
                    now.day == int(
                        info["month_day"]
                    )
                    and (
                        not last_time
                        or last_time.month != now.month
                        or last_time.year != now.year
                    )
                ):
                    event_time = datetime.strptime(
                        info["time"],
                        "%H:%M"
                    ).time()
                    if now.time() >= event_time:
                        should_send = True
            elif repeat == "yearly":
                if last_time and last_time.year == now.year:
                    continue
                try:
                    event = datetime.strptime(
                        f"{info.get('date')}.{now.year} {info.get('time')}",
                        "%d.%m.%Y %H:%M"
                    )
                except ValueError:
                    continue
                should_send = now.date() == event.date() and now >= event
            elif repeat == "once":
                event = datetime.strptime(
                    f"{info['date']}.{now.year} {info['time']}",
                    "%d.%m.%Y %H:%M"
                )
                if (
                    now >= event
                    and not last_time
                ):
                    should_send = True
            if not should_send:
                continue
            text = (
                f"🔔 {info['title']}\n\n"
            )
            if info.get("description"):
                text += info["description"]
            else:
                text += (
                    "Не забудьте про это ❤️"
                )
            try:
                await bot.send_message(
                    info["chat_id"],
                    text
                )
            except Exception as e:
                print(
                    "Ошибка отправки:",
                    e #бать
                )
                continue
            if repeat == "once":
                del reminders[rid]
            else:
                info["last_sent"] = (
                    now.isoformat()
                )
            changed = True
        if changed:
            save_data(
                reminders
            )
        await asyncio.sleep(5)

    #запуск бота
async def main():
    print(
        "Бот запущен"
    )
    migrate_data()
    asyncio.create_task(
        reminder_checker()
    )
    await dp.start_polling(
        bot
    )
if __name__ == "__main__":
    asyncio.run(main())