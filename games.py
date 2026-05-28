import random
import json
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import CallbackContext
from utils import delete_previous_message

with open("resources/specialty_details.json", "r", encoding="utf-8") as file:
    specialty_details = json.load(file)


async def load_questions():
    with open("resources/game_content.json", "r", encoding="utf-8") as file:
        return json.load(file)


def reset_test_state(context: CallbackContext, language: str = None):
    if language:
        context.user_data[f"asked_questions_{language}"] = []
        context.user_data[f"current_question_{language}"] = None
        context.user_data[f"current_options_{language}"] = None
        context.user_data[f"current_answer_{language}"] = None
    context.user_data["correct_score"] = 0
    context.user_data["total_questions"] = 0
    context.user_data["user_answers"] = []
    context.user_data["temp_answer"] = None
    context.user_data["attempts_left"] = 2


async def start_quiz(language):
    questions = await load_questions()
    filtered_questions = questions.get(language, [])
    if not filtered_questions:
        return None, None, None
    question_data = random.choice(filtered_questions)
    return question_data["question"], question_data["options"], question_data["answer"]


async def process_answer(selected_option, correct_answer):
    if selected_option == correct_answer:
        return "Правильно! 🎉"
    return "Неправильно. Спробуй ще раз!"


async def question_menu(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    all_languages = {lang for details in specialty_details.values() for lang in details["languages"]}
    keyboard = [[InlineKeyboardButton(lang, callback_data=f"lang_{lang}")] for lang in all_languages]
    keyboard.append([InlineKeyboardButton("Повернутися назад", callback_data="back_to_main")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    message = await update.callback_query.message.reply_text(
        "Виберіть мову програмування, щоб розпочати тест:",
        reply_markup=reply_markup
    )
    context.user_data["previous_message"] = message


async def language_question_handler(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    query = update.callback_query
    language = query.data.split("_")[1]
    reset_test_state(context, language)
    context.user_data["current_language"] = language
    message = await query.message.reply_text(
        f"Ви обрали мову програмування: {language}.\nНатисніть 'Розпочати тест', щоб продовжити.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Розпочати тест", callback_data=f"start_test_{language}")],
            [InlineKeyboardButton("Повернутися назад", callback_data="start")]
        ])
    )
    context.user_data["previous_message"] = message


async def start_test_handler(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    query = update.callback_query
    language = query.data.split("_")[2]
    if query.data.startswith("start_test_") and not context.user_data.get("test_in_progress"):
        reset_test_state(context, language)
        context.user_data["test_in_progress"] = True
    context.user_data["current_language"] = language
    questions = await load_questions()
    total_available = len(questions.get(language, []))
    asked_count = len(context.user_data.get(f"asked_questions_{language}", []))
    if asked_count >= total_available:
        await end_test_handler(update, context)
        return
    question, options, correct_answer = await get_next_question(language, context)
    if not question:
        await end_test_handler(update, context)
        return
    context.user_data[f"current_question_{language}"] = question
    context.user_data[f"current_options_{language}"] = options
    context.user_data[f"current_answer_{language}"] = correct_answer
    context.user_data["attempts_left"] = 2
    context.user_data["total_questions"] += 1
    keyboard = [[InlineKeyboardButton(option, callback_data=f"test_answer_{i}")] for i, option in enumerate(options)]
    reply_markup = InlineKeyboardMarkup(keyboard)
    message = await query.message.reply_text(f"Питання: {question}", reply_markup=reply_markup)
    context.user_data["previous_message"] = message


async def end_test_handler(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    correct_score = context.user_data.get("correct_score", 0)
    total_questions = context.user_data.get("total_questions", 0)
    context.user_data["test_in_progress"] = False
    if hasattr(update, 'callback_query'):
        query = update.callback_query
        message = await query.message.reply_text(
            f"Дякуємо за проходження тесту! 🙌\n\n"
            f"Правильних відповідей: {correct_score}\n"
            f"Неправильних відповідей: {total_questions - correct_score}\n\n"
            "Поверніться, коли захочете ще!",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Переглянути відповіді", callback_data="review_answers")],
                [InlineKeyboardButton("Почати новий тест", callback_data="back_to_game")],
                [InlineKeyboardButton("Повернутися на головну", callback_data="back_to_main")]
            ])
        )
    else:
        message = await update.callback_query.message.reply_text(
            f"Дякуємо за проходження тесту! 🙌\n\n"
            f"Правильних відповідей: {correct_score}\n"
            f"Неправильних відповідей: {total_questions - correct_score}\n\n"
            "Поверніться, коли захочете ще!",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Переглянути відповіді", callback_data="review_answers")],
                [InlineKeyboardButton("Почати новий тест", callback_data="back_to_game")],
                [InlineKeyboardButton("Повернутися на головну", callback_data="back_to_main")]
            ])
        )
    context.user_data["previous_message"] = message


async def review_answers_handler(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    query = update.callback_query
    user_answers = context.user_data.get("user_answers", [])
    if not user_answers:
        message = await query.message.reply_text(
            "Немає доступних відповідей для перегляду.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Повернутися до результатів", callback_data="end_test")],
                [InlineKeyboardButton("Повернутися на головну", callback_data="back_to_main")]
            ])
        )
        context.user_data["previous_message"] = message
        return
    review_text = "Огляд відповідей:\n\n"
    for i, answer in enumerate(user_answers, 1):
        review_text += f"Питання {i}: {answer['question']}\n"
        review_text += f"Ваша відповідь: {answer['user_answer']}\n"
        review_text += f"Правильна відповідь: {answer['correct_answer']}\n"
        review_text += f"Результат: {'✅' if answer['user_answer'] == answer['correct_answer'] else '❌'}\n\n"
    max_length = 4096
    if len(review_text) > max_length:
        parts = [review_text[i:i + max_length] for i in range(0, len(review_text), max_length)]
        for part in parts[:-1]:
            await query.message.reply_text(part)
        message = await query.message.reply_text(
            parts[-1],
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Повернутися до результатів", callback_data="end_test")],
                [InlineKeyboardButton("Повернутися на головну", callback_data="back_to_main")]
            ])
        )
    else:
        message = await query.message.reply_text(
            review_text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Повернутися до результатів", callback_data="end_test")],
                [InlineKeyboardButton("Повернутися на головну", callback_data="back_to_main")]
            ])
        )
    context.user_data["previous_message"] = message


async def answer_handler(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    query = update.callback_query
    selected_index = int(query.data.split("_")[2])
    language = context.user_data.get("current_language")
    options = context.user_data.get(f"current_options_{language}", [])
    correct_answer = context.user_data.get(f"current_answer_{language}")
    current_question = context.user_data.get(f"current_question_{language}")
    if not options or correct_answer not in options:
        message = await query.message.reply_text("Помилка в обробці даних.")
        context.user_data["previous_message"] = message
        return
    correct_index = options.index(correct_answer)
    selected_answer = options[selected_index]
    is_correct = selected_index == correct_index
    if is_correct or context.user_data["attempts_left"] <= 1:
        answer_data = {
            "question": current_question,
            "user_answer": selected_answer,
            "correct_answer": correct_answer
        }
        user_answers = context.user_data.get("user_answers", [])
        user_answers.append(answer_data)
        context.user_data["user_answers"] = user_answers
    questions = await load_questions()
    all_questions = questions.get(language, [])
    asked_questions = context.user_data.get(f"asked_questions_{language}", [])
    remaining_questions = [q for q in all_questions if q["question"] not in asked_questions]
    if is_correct:
        context.user_data["correct_score"] += 1
        if not remaining_questions:
            await end_test_handler(update, context)
            return
        result = "Правильно! 🎉"
        keyboard = [
            [InlineKeyboardButton("Наступне запитання", callback_data=f"start_test_{language}")],
            [InlineKeyboardButton("Завершити тест", callback_data="end_test")]
        ]
        context.user_data["attempts_left"] = 2
    else:
        context.user_data["attempts_left"] -= 1
        attempts_left = context.user_data["attempts_left"]
        if attempts_left > 0:
            result = f"Неправильно. Спробуйте ще раз! Залишилося спроб: {attempts_left}.\n\nПитання: {current_question}"
            keyboard = [
                *[[InlineKeyboardButton(option, callback_data=f"test_answer_{i}")] for i, option in enumerate(options)],
                [InlineKeyboardButton("Завершити тест", callback_data="end_test")]
            ]
        else:
            if not remaining_questions:
                await end_test_handler(update, context)
                return
            result = "Неправильно. Переходимо до наступного питання."
            keyboard = [
                [InlineKeyboardButton("Наступне запитання", callback_data=f"start_test_{language}")],
                [InlineKeyboardButton("Завершити тест", callback_data="end_test")]
            ]
            context.user_data["attempts_left"] = 2
    reply_markup = InlineKeyboardMarkup(keyboard)
    message = await query.message.reply_text(result, reply_markup=reply_markup)
    context.user_data["previous_message"] = message


async def retry_question_handler(update: Update, context: CallbackContext):
    await delete_previous_message(context)
    query = update.callback_query
    language = query.data.split("_")[3]
    question = context.user_data.get(f"current_question_{language}")
    options = context.user_data.get(f"current_options_{language}")
    if not question or not options:
        message = await query.message.reply_text("Помилка: немає поточного питання для спроби ще раз.")
        context.user_data["previous_message"] = message
        return
    attempts_left = context.user_data.get("attempts_left", 0)
    keyboard = [
        *[[InlineKeyboardButton(option, callback_data=f"test_answer_{i}") for i, option in enumerate(options)]],
        [InlineKeyboardButton("Завершити тест", callback_data="end_test")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    message = await query.message.reply_text(
        f"Залишилося спроб: {attempts_left}\n\nПитання: {question}",
        reply_markup=reply_markup
    )
    context.user_data["previous_message"] = message


async def get_next_question(language, context):
    questions = await load_questions()
    all_questions = questions.get(language, [])
    asked_questions = context.user_data.get(f"asked_questions_{language}", [])
    remaining_questions = [q for q in all_questions if q["question"] not in asked_questions]
    if not remaining_questions:
        return None, None, None
    question_data = random.choice(remaining_questions)
    asked_questions.append(question_data["question"])
    context.user_data[f"asked_questions_{language}"] = asked_questions
    return question_data["question"], question_data["options"], question_data["answer"]
