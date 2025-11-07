"""Конфигурация бота"""
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
PROXYAPI_API_KEY = os.getenv("PROXYAPI_API_KEY")
PROXYAPI_URL = "https://api.proxyapi.ru/openai/v1/chat/completions"
MODEL = os.getenv("MODEL", "gpt-4")  # Можно изменить через .env или оставить по умолчанию
MAX_CONTEXT_MESSAGES = 10

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден в .env файле")
if not PROXYAPI_API_KEY:
    raise ValueError("PROXYAPI_API_KEY не найден в .env файле")

