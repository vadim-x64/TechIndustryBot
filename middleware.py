from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ConversationHandler
from support import is_user_blocked


async def check_if_blocked(update, context):
    try:
        user_id = update.effective_user.id
        if is_user_blocked(user_id):
            keyboard = [[InlineKeyboardButton("↩️ Повернутися назад", callback_data="back_to_main")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            message_text = "⛔️ Ви заблоковані в системі. Зв'яжіться з адміністрацією для розблокування."
            if update.callback_query:
                await update.callback_query.answer()
                await update.callback_query.message.edit_text(message_text, reply_markup=reply_markup)
            else:
                await update.message.reply_text(message_text, reply_markup=reply_markup)
            return True
        return False
    except Exception as e:
        print(f"Error in check_if_blocked: {e}")
        return False


def wrap_with_blocked_check(handler):
    async def wrapped(update, context):
        is_blocked = await check_if_blocked(update, context)
        if not is_blocked:
            return await handler(update, context)
        return ConversationHandler.END

    return wrapped
