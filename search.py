import re
import json
import requests
import urllib.parse
from numpy import random
from datetime import datetime
from telegram.ext import CommandHandler, CallbackContext
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, InputMediaPhoto


def generate_ai_search_link(query: str) -> str:
    base_url = "https://chat.openai.com/?q="
    return base_url + urllib.parse.quote_plus(query)


def is_valid_domain(query: str) -> bool:
    domain_zones = {
        'com', 'net', 'org', 'edu', 'gov', 'mil',
        'ua', 'uk', 'us', 'eu', 'de', 'fr',
        'io', 'co', 'me', 'info', 'biz', 'xyz',
        'tech', 'app', 'dev', 'cloud', 'online'
    }
    domain_pattern = r'^([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+([a-zA-Z]{2,})$'
    if re.match(domain_pattern, query.lower()):
        domain_zone = query.split('.')[-1].lower()
        return domain_zone in domain_zones
    return False


def format_url(domain: str) -> str:
    if not domain.startswith(('http://', 'https://')):
        return f'https://{domain}'
    return domain


def fetch_search_content(query: str):
    encoded_query = urllib.parse.quote_plus(query)
    results = {
        "links": [],
        "news": [],
        "images": [],
    }

    google_base_url = f"https://www.google.com/search?q={encoded_query}"
    bing_base_url = f"https://www.bing.com/search?q={encoded_query}"

    news_data = [
        {
            "title": f"{query}",
            "url": f"{google_base_url}&tbm=nws",
            "date": datetime.now().strftime("%Y-%m-%d"),
            "source": "Google Новини"
        },
        {
            "title": f"{query}",
            "url": f"{bing_base_url}&news=1",
            "date": datetime.now().strftime("%Y-%m-%d"),
            "source": "Bing Новини"
        }
    ]

    results["news"] = news_data

    results["links"] = [
        {
            "title": f"{query}",
            "url": f"{google_base_url}&type=tutorial",
        },
        {
            "title": f"{query}",
            "url": f"{bing_base_url}&type=tutorial",
        }
    ]

    results["images"] = [
        {
            "url": f"https://www.google.com/search?q={encoded_query}&tbm=isch",
            "title": f"Переглянути результати пошуку зображень"
        }
    ]

    return results


def generate_search_links(query: str):
    encoded_query = urllib.parse.quote_plus(query)
    return {
        "Google": f"https://www.google.com/search?q={encoded_query}",
        "Bing": f"https://www.bing.com/search?q={encoded_query}",
    }


def fetch_additional_links(query: str):
    search_url = f"https://www.google.com/search?q={urllib.parse.quote_plus(query)}&tbm=isch"
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(search_url, headers=headers)
    links = []
    if response.status_code == 200:
        links = [search_url + f"&start={i * 10}" for i in range(1, 4)]
    return links


def load_search_examples():
    try:
        with open("resources/search_examples.json", "r", encoding="utf-8") as file:
            data = json.load(file)
            return data.get("examples", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return []


SEARCH_EXAMPLES = load_search_examples()


def get_random_example():
    return random.choice(SEARCH_EXAMPLES)


async def search_callback(update: Update, context: CallbackContext):
    await update.callback_query.answer()
    await update.callback_query.message.reply_text(
        "Хочете скористатися пошуком? 🧐\n\nP.S. Для цього необхідно ввести команду /search і запит!"
    )


def generate_google_search_link(query: str) -> str:
    base_url = "https://www.google.com/search?q="
    return base_url + urllib.parse.quote_plus(query)


async def search(update: Update, context: CallbackContext):
    if not context.args:
        example = get_random_example()
        await update.message.reply_text(
            f"🔎 Що вас цікавить? Ви можете задавати будь-яке питання!\n\n"
            f"/search {example}\n"
            f"або відкрити сайт\n"
            f"/search google.com"
        )
        return

    query = " ".join(context.args)
    if is_valid_domain(query):
        url = format_url(query)
        keyboard = [[InlineKeyboardButton("🌐 Відкрити сайт", url=url)]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            f"🔗 Виявлено доменне ім'я \n {url}\n\n"
            f"Натисніть нижче, щоб відкрити 👇",
            reply_markup=reply_markup,
            disable_web_page_preview=False
        )
        return

    search_content = fetch_search_content(query)
    response_text = f"🔍 Результати пошуку по запиту '*{query}*'\n\n"

    if search_content["news"]:
        response_text += "📰 *Перегляньте новини*\n"
        response_text += f"👉 [{search_content['news'][0]['title']}]({search_content['news'][0]['url']}) {search_content['news'][0]['source']}\n"
        response_text += f"👉 [{search_content['news'][1]['title']}]({search_content['news'][1]['url']}) {search_content['news'][1]['source']}\n\n"

    if search_content["links"]:
        response_text += "📚 *Рекомендовані лінки*\n"
        response_text += f"👉 [{search_content['links'][0]['title']}]({search_content['links'][0]['url']})\n"
        response_text += f"👉 [{search_content['links'][1]['title']}]({search_content['links'][1]['url']})\n\n"

    if search_content["images"]:
        response_text += "📸 *Перегляньте зображення*\n"
        image_url = search_content["images"][0]["url"]
        response_text += f"{image_url}\n\n"

    encoded_query = urllib.parse.quote_plus(query)
    keyboard = [
        [
            InlineKeyboardButton("🌐 Google", url=f"https://www.google.com/search?q={encoded_query}"),
            InlineKeyboardButton("🤖 Запитати в ШІ", url=generate_ai_search_link(query))
        ],
        [
            InlineKeyboardButton("📸 Зображення", url=f"https://www.google.com/search?q={encoded_query}&tbm=isch"),
        ],
    ]

    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        await update.message.reply_text(
            response_text,
            reply_markup=reply_markup,
            parse_mode="Markdown",
            disable_web_page_preview=False
        )
    except Exception as e:
        print(f"Упс! Щось пішло не так -> {e}")
        await update.message.reply_text(
            "Сталася помилка по результатах пошуку! Спробуйте, будь ласка, ще раз."
        )


search_handler = CommandHandler("search", search)


async def search_images_callback(update: Update, context: CallbackContext):
    query = update.callback_query.data.split('_')[2]
    search_content = fetch_search_content(query)
    if search_content["images"]:
        media_group = []
        for image in search_content["images"][:5]:
            media_group.append(
                InputMediaPhoto(
                    media=image["url"],
                    caption=image["title"]
                )
            )
        await update.callback_query.message.reply_media_group(media=media_group)
    await update.callback_query.answer()


async def search_news_callback(update: Update, context: CallbackContext):
    query = update.callback_query.data.split('_')[2]
    search_content = fetch_search_content(query)
    if search_content["news"]:
        news_text = f"📰 *Новини по запиту '{query}':*\n\n"
        for news in search_content["news"]:
            news_text += f"[{news['title']}]({news['url']})\n"
            news_text += f"{news['date']} - {news['source']}\n\n"
        await update.callback_query.message.edit_text(
            news_text,
            parse_mode="Markdown",
            disable_web_page_preview=True
        )
    await update.callback_query.answer()
