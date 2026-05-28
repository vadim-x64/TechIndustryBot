from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import CallbackContext
from education import education_menu, specialty_details_handler, show_language_resources
from games import process_answer
from utils import delete_previous_message


async def start(update: Update, context: CallbackContext):
    if update.callback_query:
        await update.callback_query.answer()
    await delete_previous_message(context)
    user = update.effective_user
    username = user.first_name if user else "Друже"
    welcome_message = (
        f"👋 Привіт, {username}! 🚀\n\n"
        "Ласкаво просимо до твого персонального провідника у світі IT!\n\n"
        "Цей бот - твій надійний помічник у вивченні програмування, де:\n"
        "• 🎓 Можна обрати напрямок навчання\n"
        "• 📚 Знайти корисні ресурси\n"
        "• 🎮 Розвиватися через цікаві завдання\n\n"
        "Готовий розпочати захоплюючу подорож у світ технологій?"
    )
    keyboard = [
        [InlineKeyboardButton("🖥️ Напрямки навчання", callback_data="education")],
        [InlineKeyboardButton("🗄️ Збережені матеріали", callback_data="show_saved_content")],
        [InlineKeyboardButton("🕹 Вікторина", callback_data="games")],
        [InlineKeyboardButton("🔍 Пошук", callback_data="search")],
        [InlineKeyboardButton("🤝 Підтримка", callback_data="support")],
        [InlineKeyboardButton("❓ FAQ", callback_data="help")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    if update.callback_query:
        message = update.callback_query.message
    else:
        message = update.effective_message
    if message:
        new_message = await message.reply_text(welcome_message, reply_markup=reply_markup)
        context.user_data["previous_message"] = new_message
    else:
        await update.effective_chat.send_message(welcome_message, reply_markup=reply_markup)


async def help(update: Update, context: CallbackContext):
    if update.callback_query:
        await update.callback_query.answer()
    await delete_previous_message(context)

    help_message = (
        "Доступні команди:\n\n"
        "/start - Почати діалог\n"
        "/education - Обрати напрямок навчання\n"
        "/saved - Збережені матеріали\n"
        "/quiz - Пройти вікторину\n"
        "/search - Пошук інформації\n"
        "/support - Підтримка\n"
        "/help - Доступні команди\n\n"
        "Версія v0.1\n\n"
    )

    # Create a keyboard with a "Back to Main" button
    keyboard = [
        [InlineKeyboardButton("⬅️ На головну", callback_data="back_to_main")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        message = update.callback_query.message
    else:
        message = update.effective_message

    if message:
        new_message = await message.reply_text(help_message, reply_markup=reply_markup)
        context.user_data["previous_message"] = new_message
    else:
        await update.effective_chat.send_message(help_message, reply_markup=reply_markup)


async def education_handler(update, context):
    await education_menu(update, context)


async def specialty_handler(update, context):
    query = update.callback_query
    await specialty_details_handler(update, context, query.data)


async def language_handler(update, context):
    query = update.callback_query
    language = query.data.split("_")[1]
    await show_language_resources(update, context, language)


async def unknown_command_handler(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    unknown_message = "❌ Такої команди не існує. Скористайтеся /help, щоб переглянути список доступних команд."
    try:
        if update.message and update.message.text.startswith('/'):
            await update.message.delete()
    except Exception as e:
        print(f"Error deleting user message: {e}")
    new_message = await update.message.reply_text(unknown_message)
    context.user_data["previous_message"] = new_message


async def games_handler(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    from games import specialty_details
    all_languages = {lang for details in specialty_details.values() for lang in details["languages"]}
    keyboard = [[InlineKeyboardButton(lang, callback_data=f"start_test_{lang}")] for lang in all_languages]
    keyboard.append([InlineKeyboardButton("🔙 Повернутися назад", callback_data="back_to_main")])
    if update.callback_query:
        message = await update.callback_query.message.reply_text(
            "Оберіть мову програмування для вікторини:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        await update.callback_query.answer()
    else:
        message = await update.message.reply_text(
            "Оберіть мову програмування для вікторини:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    context.user_data["previous_message"] = message


async def games_process_answer(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    query = update.callback_query
    selected_option = query.data.split("_")[1]
    correct_answer = context.user_data.get("correct_answer")
    result_message = await process_answer(selected_option, correct_answer)
    await query.answer()
    message = await query.message.reply_text(result_message)
    context.user_data["previous_message"] = message
