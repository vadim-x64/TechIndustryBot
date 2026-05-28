import json
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import CallbackContext
from save_content import save_content, show_saved_content, show_specific_saved_content
from utils import delete_previous_message

with open("resources/language_resources.json", "r", encoding="utf-8") as file:
    language_resources = json.load(file)

with open("resources/specialty_details.json", "r", encoding="utf-8") as file:
    specialty_details = json.load(file)


async def specialty_details_handler(update: Update, context: CallbackContext, specialty: str):
    await delete_previous_message(context)
    context.user_data["current_specialty"] = specialty
    details = specialty_details[specialty]
    description = details["description"]
    languages = details["languages"]
    keyboard = [[InlineKeyboardButton(language, callback_data=f"lang_{language}") for language in languages],
                [InlineKeyboardButton("Повернутися назад", callback_data="back_to_specialties")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    new_message = await update.callback_query.message.reply_text(
        f"{description}\n\nОсь мови програмування, які використовуються в цьому напрямку:",
        reply_markup=reply_markup
    )
    context.user_data["previous_message"] = new_message


async def show_language_resources(update: Update, context: CallbackContext, language: str):
    await delete_previous_message(context)
    context.user_data["current_language"] = language
    resources = language_resources.get(language, {})
    description = resources.get("description", "Детальна інформація про мову програмування.")
    context.user_data["resources"] = {
        "language": language,
        "videos": resources.get("videos", []),
        "books": resources.get("books", []),
        "roadmaps": resources.get("roadmaps", []),
        "current_index": {"videos": 0, "books": 0, "roadmaps": 0},
    }
    keyboard = [
        [InlineKeyboardButton("Відео", callback_data="education_next_videos")],
        [InlineKeyboardButton("Книги", callback_data="education_next_books")],
        [InlineKeyboardButton("Роадмапи", callback_data="education_next_roadmaps")],
        [InlineKeyboardButton("Повернутися назад", callback_data="education_back_to_languages")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    new_message = await update.callback_query.message.reply_text(
        f"📘 Мова програмування: {language}\n\n{description}",
        reply_markup=reply_markup
    )
    context.user_data["previous_message"] = new_message


async def education_menu(update: Update, context: CallbackContext):
    if "previous_message" in context.user_data:
        try:
            await context.user_data["previous_message"].delete()
        except:
            pass
    keyboard = [
        [InlineKeyboardButton("Backend", callback_data="backend")],
        [InlineKeyboardButton("Frontend", callback_data="frontend")],
        [InlineKeyboardButton("GameDev", callback_data="gamedev")],
        [InlineKeyboardButton("Low-Level Developer", callback_data="lowlevel")],
        [InlineKeyboardButton("DevOps", callback_data="devOps")],
        [InlineKeyboardButton("Повернутися назад", callback_data="back_to_main")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    if update.callback_query:
        new_message = await update.callback_query.message.reply_text(
            "Щоб розпочати подорож у світ програмування, важливо вибрати свою спеціальність. Кожен шлях має свої можливості та виклики. Ось декілька напрямків, на які варто звернути увагу:\n\n"
            "• 💻 Backend - Для тих, хто хоче створювати потужні серверні рішення.\n\n"
            "• 🌐 Frontend - Ідеальний вибір для тих, хто прагне розвивати зовнішній вигляд веб-сайтів і додатків.\n\n"
            "• 🎮 GameDev - Для любителів створювати відеоігри та інтерактивні світи.\n\n"
            "• 🖥️ Low-Level Developer - Для тих, хто хоче працювати з апаратним забезпеченням і оптимізацією на найглибшому рівні.\n\n"
            "Виберіть свою спеціальність, і давайте почнемо розвиватися разом!",
            reply_markup=reply_markup
        )
    elif update.message:
        new_message = await update.message.reply_text(
            "Щоб розпочати подорож у світ програмування, важливо вибрати свою спеціальність. Кожен шлях має свої можливості та виклики. Ось декілька напрямків, на які варто звернути увагу:\n\n"
            "• 💻 Backend - Для тих, хто хоче створювати потужні серверні рішення.\n\n"
            "• 🌐 Frontend - Ідеальний вибір для тих, хто прагне розвивати зовнішній вигляд веб-сайтів і додатків.\n\n"
            "• 🎮 GameDev - Для любителів створювати відеоігри та інтерактивні світи.\n\n"
            "• 🖥️ Low-Level Developer - Для тих, хто хоче працювати з апаратним забезпеченням і оптимізацією на найглибшому рівні.\n\n"
            "Виберіть свою спеціальність, і давайте почнемо розвиватися разом!",
            reply_markup=reply_markup
        )
    context.user_data["previous_message"] = new_message


async def send_next_video(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    resources = context.user_data["resources"]
    videos = resources.get("videos", [])
    index = resources["current_index"]["videos"]
    context.user_data["current_category"] = "videos"
    if index < len(videos):
        video_message = f"🎥 [Video {index + 1}]({videos[index]})"
        resources["current_index"]["videos"] += 1

        new_message = await update.callback_query.message.reply_text(
            video_message,
            parse_mode="Markdown",
            reply_markup=get_navigation_keyboard("videos"),
        )
        context.user_data["previous_message"] = new_message
    else:
        new_message = await update.callback_query.message.reply_text(
            "🎥 Перегляньте іншу категорію.", reply_markup=get_navigation_keyboard("videos")
        )
        context.user_data["previous_message"] = new_message


async def send_next_book(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    resources = context.user_data["resources"]
    books = resources.get("books", [])
    index = resources["current_index"]["books"]
    context.user_data["current_category"] = "books"
    if index < len(books):
        book_message = f"📚 {books[index]}"
        resources["current_index"]["books"] += 1
        new_message = await update.callback_query.message.reply_text(
            book_message, reply_markup=get_navigation_keyboard("books")
        )
        context.user_data["previous_message"] = new_message
    else:
        new_message = await update.callback_query.message.reply_text(
            "📚 Перегляньте іншу категорію.", reply_markup=get_navigation_keyboard("books")
        )
        context.user_data["previous_message"] = new_message


async def send_next_roadmap(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    resources = context.user_data["resources"]
    roadmaps = resources.get("roadmaps", [])
    index = resources["current_index"]["roadmaps"]
    context.user_data["current_category"] = "roadmaps"
    if index < len(roadmaps):
        roadmap_message = f"🗺️ [Roadmap {index + 1}]({roadmaps[index]})"
        resources["current_index"]["roadmaps"] += 1
        new_message = await update.callback_query.message.reply_text(
            roadmap_message,
            parse_mode="Markdown",
            reply_markup=get_navigation_keyboard("roadmaps"),
        )
        context.user_data["previous_message"] = new_message
    else:
        new_message = await update.callback_query.message.reply_text(
            "🗺️ Перегляньте іншу категорію.", reply_markup=get_navigation_keyboard("roadmaps")
        )
        context.user_data["previous_message"] = new_message


def get_navigation_keyboard(current_category):
    buttons = [
        [InlineKeyboardButton("Показати відео", callback_data=f"education_next_videos")],
        [InlineKeyboardButton("Показати книги", callback_data="education_next_books")],
        [InlineKeyboardButton("Показати роадмапи", callback_data="education_next_roadmaps")],
        [InlineKeyboardButton("Зберегти", callback_data="save_current_content")],
        [InlineKeyboardButton("Повернутися назад", callback_data="education_back_to_education")],
    ]
    return InlineKeyboardMarkup(buttons)


async def education_back_to_specialties(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    await education_menu(update, context)


async def education_back_to_languages(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    current_specialty = context.user_data.get("current_specialty")
    if current_specialty:
        await specialty_details_handler(update, context, current_specialty)
    else:
        await education_menu(update, context)


async def education_next_content(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()
    try:
        callback_data = query.data
        if callback_data == "save_current_content":
            await save_content(update, context)
        elif callback_data == "show_saved_content":
            await show_saved_content(update, context)
        elif callback_data.startswith("show_saved_"):
            await show_specific_saved_content(update, context)
        if "education_next_" in callback_data:
            category = callback_data.split("_")[-1]
            resources = context.user_data["resources"]
            if category != resources.get("current_category"):
                resources["current_category"] = category
            if category == "videos":
                if "videos" not in resources["current_index"]:
                    resources["current_index"]["videos"] = 0
                await send_next_video(update, context)
            elif category == "books":
                if "books" not in resources["current_index"]:
                    resources["current_index"]["books"] = 0
                await send_next_book(update, context)
            elif category == "roadmaps":
                if "roadmaps" not in resources["current_index"]:
                    resources["current_index"]["roadmaps"] = 0
                await send_next_roadmap(update, context)
        elif "education_back_to_education" in callback_data:
            await education_back_to_languages(update, context)
        elif "education_back_to_specialties" in callback_data:
            await education_back_to_specialties(update, context)
    except Exception as e:
        print(f"Error in navigation: {e}")
        await query.message.reply_text("Виникла помилка. Спробуйте знову.")
