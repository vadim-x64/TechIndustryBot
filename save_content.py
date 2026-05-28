import json
import os
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import CallbackContext
from utils import delete_previous_message
import asyncio

SAVED_CONTENT_FILE = 'resources/saved_content.json'

CATEGORY_TRANSLATIONS = {
    "videos": "відео",
    "books": "книги",
    "roadmaps": "роадмапи"
}


def load_saved_content():
    if not os.path.exists(SAVED_CONTENT_FILE):
        with open(SAVED_CONTENT_FILE, 'w', encoding='utf-8') as file:
            json.dump({}, file)
        return {}
    with open(SAVED_CONTENT_FILE, 'r', encoding='utf-8') as file:
        try:
            return json.load(file)
        except json.JSONDecodeError:
            return {}


def save_content_to_file(saved_content):
    with open(SAVED_CONTENT_FILE, 'w', encoding='utf-8') as file:
        json.dump(saved_content, file, ensure_ascii=False, indent=4)


async def save_content(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()
    resources = context.user_data.get("resources", {})
    current_category = resources.get("current_category")
    current_index = resources["current_index"].get(current_category, 0) - 1
    language = resources.get("language")
    if current_category and language:
        saved_content = load_saved_content()
        user_id = str(update.effective_user.id)
        if user_id not in saved_content:
            saved_content[user_id] = {"videos": [], "books": [], "roadmaps": []}
        content_list = resources.get(current_category, [])
        if 0 <= current_index < len(content_list):
            content_to_save = content_list[current_index]
            if content_to_save not in saved_content[user_id][current_category]:
                saved_content[user_id][current_category].append(content_to_save)
                save_content_to_file(saved_content)
                category_name = CATEGORY_TRANSLATIONS.get(current_category, current_category)
                message = await query.message.reply_text(f"✅ Контент збережено в категорію: {category_name}")
            else:
                message = await query.message.reply_text("❌ Цей контент вже збережено")
            await delete_message_with_delay(context, message.chat_id, message.message_id)


async def show_saved_content(update: Update, context: CallbackContext):
    query = update.callback_query
    if query:
        await query.answer()
        await delete_previous_message(context)
    else:
        await delete_previous_message(context)
    user_id = str(update.effective_user.id)
    saved_content = load_saved_content()
    if user_id not in saved_content:
        if query:
            message = await query.message.reply_text(
                "У вас ще немає збережених матеріалів. Оберіть напрямок навчання /education.")
        else:
            message = await update.message.reply_text(
                "У вас ще немає збережених матеріалів. Оберіть напрямок навчання /education.")
        context.user_data["previous_message"] = message
        return
    user_saved = saved_content[user_id]
    total_saved = sum(len(user_saved[category]) for category in ['videos', 'books', 'roadmaps'])
    message_text = f"🗄️ Ваші збережені матеріали:\n\n"
    message_text += f"Всього збережено: {total_saved}\n"
    message_text += f"• 📹 Відео: {len(user_saved['videos'])}\n"
    message_text += f"• 📚 Книги: {len(user_saved['books'])}\n"
    message_text += f"• 🗺️ Роадмапи: {len(user_saved['roadmaps'])}\n\n"
    keyboard = [
        [InlineKeyboardButton("Показати відео", callback_data="show_saved_videos")],
        [InlineKeyboardButton("Показати книги", callback_data="show_saved_books")],
        [InlineKeyboardButton("Показати роадмапи", callback_data="show_saved_roadmaps")],
        [InlineKeyboardButton("Назад", callback_data="back_to_main")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    if query:
        message = await query.message.reply_text(message_text, reply_markup=reply_markup)
    else:
        message = await update.message.reply_text(message_text, reply_markup=reply_markup)
    context.user_data["previous_message"] = message


async def show_specific_saved_content(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()
    category = query.data.split('_')[-1].rstrip('s') + 's'
    user_id = str(update.effective_user.id)
    saved_content = load_saved_content()
    if user_id not in saved_content or not saved_content[user_id][category]:
        category_name = CATEGORY_TRANSLATIONS.get(category, category)
        message = await query.message.reply_text(f"Немає збережених {category_name}")
        await delete_message_with_delay(context, message.chat_id, message.message_id)
        return
    await delete_previous_message(context)
    content_list = saved_content[user_id][category]
    emoji_map = {"videos": "🎥", "books": "📚", "roadmaps": "🗺️"}
    category_name = CATEGORY_TRANSLATIONS.get(category, category)
    message_text = f"{emoji_map.get(category, '')} Збережені {category_name}:\n\n"
    for idx, content in enumerate(content_list, 1):
        if isinstance(content, dict):
            title = content.get('title', 'Без назви')
        else:
            title = content
        message_text += f"{idx}. {title}\n"
    keyboard = [
        [InlineKeyboardButton("Видалити всі", callback_data=f"delete_all_{category}")],
        [InlineKeyboardButton("Назад", callback_data="show_saved_content")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    message = await query.message.reply_text(message_text, reply_markup=reply_markup)
    context.user_data["previous_message"] = message


async def delete_all_category_content(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()
    category = query.data.split('_')[-1].rstrip('s') + 's'
    category_name = CATEGORY_TRANSLATIONS.get(category, category)
    user_id = str(update.effective_user.id)
    saved_content = load_saved_content()
    if user_id in saved_content:
        saved_content[user_id][category] = []
        save_content_to_file(saved_content)
    reply_message = await query.message.reply_text(f"Усі {category_name} були видалені.")
    await delete_message_with_delay(context, update.effective_chat.id, reply_message.message_id)
    await show_saved_content(update, context)


async def delete_message_with_delay(context: CallbackContext, chat_id: int, message_id: int, delay: int = 2):
    await asyncio.sleep(delay)
    try:
        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception as e:
        print(f"Failed to delete message: {e}")
