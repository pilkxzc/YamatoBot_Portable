from dotenv import load_dotenv
import logging
import json
import os

load_dotenv()
# OpenAI генерація ВИМКНЕНА
# OAI_TOKEN = os.getenv("oai_token")
# client = AsyncOpenAI(api_key=OAI_TOKEN)

def load_system_prompt(file_path: str = "system_prompt.txt") -> str:
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            try:
                data = f.read()
            except:
                data ="system_promp: Ты полезный AI-ассистент."
            return data
    except FileNotFoundError:
        print(f"Файл {file_path} не найден. Используется промпт по умолчанию.")
        return "Ты полезный AI-ассистент."


SYSTEM_PROMPT = load_system_prompt()
TEMPER = 0.7
MAX_TOKEN = 300

async def create_response(text: str, history: list):
    """
    OpenAI генерація ВИМКНЕНА
    Повертаємо просту відповідь замість генерації через API
    """
    return "Дякую за повідомлення! Функція AI-відповідей тимчасово вимкнена."

