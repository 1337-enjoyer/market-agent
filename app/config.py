import os

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден! Проверь .env")

PROXYAPI_KEY = os.getenv("PROXYAPI_KEY")
API_BASE_URL = os.getenv("API_BASE_URL", "https://api.proxyapi.ru/openai/v1")

# Модели
VISION_MODEL = os.getenv("VISION_MODEL", "openai/gpt-4o")
TEXT_MODEL = os.getenv("TEXT_MODEL", "openai/gpt-4o-mini")

# Хранилище
STORAGE_DIR = os.getenv("STORAGE_DIR", "storage")
MAX_TG_FILE_MB = int(os.getenv("MAX_TG_FILE_MB", "20"))
