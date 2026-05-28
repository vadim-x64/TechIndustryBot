import json
import os
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from pathlib import Path
from config import WAITING_FOR_MESSAGE, WAITING_FOR_ADMIN_REPLY, SUPPORT_CHANNEL_ID
from utils import delete_previous_message
import warnings
from telegram.ext import (
    CallbackContext, ConversationHandler, CallbackQueryHandler, CommandHandler, MessageHandler, filters)

warnings.simplefilter("ignore", UserWarning)


def ensure_resources_directory():
    Path("resources").mkdir(exist_ok=True)


def ensure_blocked_users_file():
    file_path = 'resources/blocked_users.json'
    if not os.path.exists(file_path):
        with open(file_path, 'w', encoding='utf-8') as file:
            json.dump({}, file)


def load_blocked_users():
    ensure_resources_directory()
    ensure_blocked_users_file()
    try:
        with open('resources/blocked_users.json', 'r', encoding='utf-8') as file:
            content = file.read().strip()
            if not content:
                return {}
            return json.loads(content)
    except json.JSONDecodeError:
        with open('resources/blocked_users.json', 'w', encoding='utf-8') as file:
            json.dump({}, file)
        return {}
    except Exception as e:
        print(f"Error loading blocked users: {e}")
        return {}


def save_blocked_users(blocked_users):
    ensure_resources_directory()
    try:
        with open('resources/blocked_users.json', 'w', encoding='utf-8') as file:
            json.dump(blocked_users, file, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"Error saving blocked users: {e}")
        return False


def is_user_blocked(user_id):
    try:
        blocked_users = load_blocked_users()
        return blocked_users.get(str(user_id), {}).get('blocked', False)
    except Exception as e:
        print(f"Error checking if user is blocked: {e}")
        return False


async def support_menu(update: Update, context: CallbackContext):
    if update.callback_query:
        await update.callback_query.answer()
    if is_user_blocked(update.effective_user.id):
        keyboard = [[InlineKeyboardButton("↩️ Повернутися назад", callback_data="back_to_main")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        message_text = "⛔️ Ви заблоковані в системі. Зв'яжіться з адміністрацією для розблокування."
    else:
        keyboard = [
            [InlineKeyboardButton("📝 Написати повідомлення", callback_data="write_support")],
            [InlineKeyboardButton("↩️ Повернутися назад", callback_data="back_to_main")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        message_text = (
            "Тут ви можете залишити своє повідомлення для команди підтримки.\n"
            "• Поділіться своїми враженнями\n"
            "• Запропонуйте ідеї для покращення\n"
            "• Повідомте про проблему\n\n"
            "ℹ️ Максимальна довжина повідомлення - 100 слів"
        )
    if update.callback_query:
        await update.callback_query.message.edit_text(message_text, reply_markup=reply_markup)
    else:
        await update.message.reply_text(message_text, reply_markup=reply_markup)


async def start_support_message(update: Update, context: CallbackContext):
    if is_user_blocked(update.effective_user.id):
        keyboard = [[InlineKeyboardButton("↩️ Повернутися назад", callback_data="back_to_main")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.callback_query.message.edit_text(
            "⛔️ Ви заблоковані в системі. Зв'яжіться з адміністрацією для розблокування.",
            reply_markup=reply_markup
        )
        return ConversationHandler.END
    await update.callback_query.answer()
    keyboard = [[InlineKeyboardButton("❌ Скасувати", callback_data="cancel_support")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    message = await update.callback_query.message.edit_text(
        "📝 Будь ласка, напишіть ваше повідомлення (максимум 100 слів).",
        reply_markup=reply_markup
    )
    context.user_data["previous_message"] = message
    return WAITING_FOR_MESSAGE


async def handle_admin_reply(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()
    user_id = query.data.split('_')[1]
    context.user_data['reply_to_user_id'] = user_id
    context.user_data['original_message'] = query.message
    keyboard = [[InlineKeyboardButton("❌ Скасувати", callback_data="cancel_reply")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.message.reply_text(
        "📝 Введіть відповідь для користувача:",
        reply_markup=reply_markup
    )
    return WAITING_FOR_ADMIN_REPLY


async def process_support_message(update: Update, context: CallbackContext):
    if is_user_blocked(update.effective_user.id):
        keyboard = [[InlineKeyboardButton("↩️ Повернутися в головне меню", callback_data="back_to_main")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            "⛔️ Ви заблоковані в системі. Зв'яжіться з адміністрацією для розблокування.",
            reply_markup=reply_markup
        )
        return ConversationHandler.END
    await delete_previous_message(context)
    message_text = update.message.text
    if len(message_text.split()) > 100:
        message = await update.message.reply_text(
            "⚠️ Ваше повідомлення перевищує ліміт у 100 слів. Будь ласка, скоротіть його."
        )
        context.user_data["previous_message"] = message
        return WAITING_FOR_MESSAGE
    user = update.effective_user
    username = f"@{user.username}" if user.username else "Немає username"
    full_name = user.full_name if user.full_name else "Немає імені"
    keyboard = [
        [
            InlineKeyboardButton("📝 Відповісти", callback_data=f"reply_{user.id}"),
            InlineKeyboardButton("🚫 Заблокувати", callback_data=f"block_{user.id}")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    admin_message = (
        "📬 Нове повідомлення підтримки\n\n"
        f"👤 Від користувача:\n"
        f"• Ім'я: {full_name}\n"
        f"• Username: {username}\n"
        f"• ID: {user.id}\n\n"
        f"📝 Повідомлення:\n{message_text}"
    )
    try:
        await context.bot.send_message(
            chat_id=SUPPORT_CHANNEL_ID,
            text=admin_message,
            reply_markup=reply_markup,
            parse_mode=ParseMode.HTML
        )
        keyboard = [[InlineKeyboardButton("↩️ Повернутися в головне меню", callback_data="back_to_main")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        message = await update.message.reply_text(
            "✅ Дякуємо за ваше повідомлення! Воно було успішно відправлене команді підтримки.",
            reply_markup=reply_markup
        )
        context.user_data["previous_message"] = message
    except Exception as e:
        message = await update.message.reply_text(
            "❌ Вибачте, сталася помилка при відправці повідомлення. Спробуйте пізніше."
        )
        context.user_data["previous_message"] = message
        print(f"Error sending support message: {e}")
    return ConversationHandler.END


async def cancel_support(update: Update, context: CallbackContext):
    if update.callback_query:
        await update.callback_query.answer()
        keyboard = [[InlineKeyboardButton("↩️ Повернутися в головне меню", callback_data="back_to_main")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.callback_query.message.edit_text(
            "❌ Операцію скасовано.",
            reply_markup=reply_markup
        )
    if 'admin_reply' in context.user_data:
        del context.user_data['admin_reply']
    return ConversationHandler.END


async def cancel_support_admin(update: Update, context: CallbackContext):
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.message.delete()
    if 'admin_reply' in context.user_data:
        del context.user_data['admin_reply']
    return ConversationHandler.END


async def send_admin_reply(update: Update, context: CallbackContext):
    try:
        user_id = context.user_data.get('reply_to_user_id')
        reply_text = update.message.text
        original_message = context.user_data.get('original_message')
        if not user_id:
            await update.message.reply_text("❌ Помилка: ID користувача не знайдено.")
            return ConversationHandler.END
        await context.bot.send_message(
            chat_id=user_id,
            text=f"📬 Відповідь від підтримки:\n\n{reply_text}"
        )
        if original_message:
            keyboard = [
                [
                    InlineKeyboardButton("📝 Відповісти", callback_data=f"reply_{user_id}"),
                    InlineKeyboardButton("🚫 Заблокувати", callback_data=f"block_{user_id}")
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            current_reply_markup = original_message.reply_markup.to_dict() if original_message.reply_markup else None
            new_reply_markup = reply_markup.to_dict()
            if current_reply_markup != new_reply_markup:
                await original_message.edit_reply_markup(reply_markup=reply_markup)
        await update.message.reply_text("✅ Відповідь успішно відправлено користувачу.")
    except Exception as e:
        print(f"Error sending admin reply: {e}")
        await update.message.reply_text("❌ Помилка при відправці відповіді користувачу.")
    context.user_data.clear()
    return ConversationHandler.END


async def handle_user_block(update: Update, context: CallbackContext):
    query = update.callback_query
    await query.answer()
    try:
        user_id = query.data.split('_')[1]
        blocked_users = load_blocked_users()
        current_state = blocked_users.get(str(user_id), {}).get('blocked', False)
        new_state = not current_state
        if str(user_id) not in blocked_users:
            blocked_users[str(user_id)] = {}
        blocked_users[str(user_id)]['blocked'] = new_state
        if save_blocked_users(blocked_users):
            button_text = "🔓 Розблокувати" if new_state else "🚫 Заблокувати"
            state_text = "заблокований" if new_state else "розблокований"
            keyboard = [
                [
                    InlineKeyboardButton("📝 Відповісти", callback_data=f"reply_{user_id}"),
                    InlineKeyboardButton(button_text, callback_data=f"block_{user_id}")
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.edit_reply_markup(reply_markup=reply_markup)
            await query.message.reply_text(f"✅ Користувач {state_text}!")
        else:
            await query.message.reply_text("❌ Помилка при збереженні статусу блокування.")
    except Exception as e:
        print(f"Error in handle_user_block: {e}")
        await query.message.reply_text("❌ Помилка при зміні статусу блокування користувача.")


def get_support_handlers():
    user_conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_support_message, pattern="^write_support$")],
        states={
            WAITING_FOR_MESSAGE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_support_message)
            ]
        },
        fallbacks=[
            CallbackQueryHandler(cancel_support, pattern="^cancel_support$"),
            CommandHandler("cancel", cancel_support)
        ],
        per_message=False
    )
    admin_conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(handle_admin_reply, pattern="^reply_")],
        states={
            WAITING_FOR_ADMIN_REPLY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, send_admin_reply)
            ]
        },
        fallbacks=[
            CallbackQueryHandler(cancel_support_admin, pattern="^cancel_reply$"),
            CommandHandler("cancel", cancel_support_admin)
        ],
        per_message=False
    )
    return user_conv_handler, admin_conv_handler
