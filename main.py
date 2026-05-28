from telegram.ext import Application, MessageHandler, filters, CommandHandler, CallbackQueryHandler
from config import TOKEN
from education import education_next_content, education_back_to_specialties, education_back_to_languages
from games import start_test_handler, answer_handler, end_test_handler, review_answers_handler
from handlers import start, help, education_handler, specialty_handler, language_handler, games_handler, \
    unknown_command_handler
from middleware import wrap_with_blocked_check
from save_content import save_content, show_saved_content, show_specific_saved_content, delete_all_category_content
from search import search_callback, search, search_images_callback, search_news_callback
from support import support_menu, handle_user_block, get_support_handlers


def main():
    application = Application.builder().token(TOKEN).build()
    application.add_handler(CommandHandler("start", wrap_with_blocked_check(start)))
    application.add_handler(CommandHandler("education", wrap_with_blocked_check(education_handler)))
    application.add_handler(CommandHandler("help", wrap_with_blocked_check(help)))
    application.add_handler(CommandHandler("saved", wrap_with_blocked_check(show_saved_content)))
    application.add_handler(CommandHandler("quiz", wrap_with_blocked_check(games_handler)))
    application.add_handler(CommandHandler("search", search))
    application.add_handler(CallbackQueryHandler(search_images_callback, pattern="^search_images_"))
    application.add_handler(CallbackQueryHandler(search_news_callback, pattern="^search_news_"))
    application.add_handler(CallbackQueryHandler(search_callback, pattern="^search$"))
    application.add_handler(CommandHandler("support", support_menu))
    application.add_handler(CallbackQueryHandler(wrap_with_blocked_check(help), pattern="^help$"))
    application.add_handler(CallbackQueryHandler(education_next_content, pattern="^education_next_"))
    application.add_handler(
        CallbackQueryHandler(wrap_with_blocked_check(education_next_content), pattern="education_back_to_education"))
    application.add_handler(CallbackQueryHandler(start, pattern="^back_to_main$"))
    application.add_handler(CallbackQueryHandler(wrap_with_blocked_check(education_handler), pattern="^(education)$"))
    application.add_handler(
        CallbackQueryHandler(specialty_handler, pattern="^(backend|frontend|gamedev|lowlevel|devOps)$"))
    application.add_handler(CallbackQueryHandler(language_handler, pattern="^lang_"))
    application.add_handler(CallbackQueryHandler(education_back_to_specialties, pattern="^back_to_specialties$"))
    application.add_handler(CallbackQueryHandler(education_back_to_languages, pattern="^education_back_to_languages$"))
    application.add_handler(
        CallbackQueryHandler(wrap_with_blocked_check(show_saved_content), pattern="^show_saved_content$"))
    application.add_handler(CallbackQueryHandler(wrap_with_blocked_check(show_specific_saved_content),
                                                 pattern="^show_saved_(videos|books|roadmaps)$"))
    application.add_handler(
        CallbackQueryHandler(wrap_with_blocked_check(save_content), pattern="^save_current_content$"))
    application.add_handler(
        CallbackQueryHandler(show_specific_saved_content, pattern="^show_saved_(videos|books|roadmaps)$"))
    application.add_handler(
        CallbackQueryHandler(delete_all_category_content, pattern="^delete_all_(videos|books|roadmaps)$"))
    application.add_handler(CallbackQueryHandler(wrap_with_blocked_check(games_handler), pattern="^games$"))
    application.add_handler(CallbackQueryHandler(games_handler, pattern="^back_to_game$"))
    application.add_handler(CallbackQueryHandler(wrap_with_blocked_check(start_test_handler), pattern="^start_test_"))
    application.add_handler(CallbackQueryHandler(answer_handler, pattern="^test_answer_"))
    application.add_handler(CallbackQueryHandler(start_test_handler, pattern="^test_answer_retry_"))
    application.add_handler(CallbackQueryHandler(end_test_handler, pattern="^end_test$"))
    application.add_handler(CallbackQueryHandler(review_answers_handler, pattern="^review_answers$"))
    application.add_handler(CallbackQueryHandler(support_menu, pattern="^support$"))
    application.add_handler(CallbackQueryHandler(handle_user_block, pattern="^block_"))
    user_conv_handler, admin_conv_handler = get_support_handlers()
    application.add_handler(user_conv_handler)
    application.add_handler(admin_conv_handler)
    application.add_handler(MessageHandler(filters.COMMAND, unknown_command_handler))
    application.run_polling()


if __name__ == "__main__":
    main()
