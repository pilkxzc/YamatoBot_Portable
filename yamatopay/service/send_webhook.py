import requests
import os
import logging
from dotenv import load_dotenv
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
load_dotenv()
import json

WEBHOOK_SECRET = os.getenv("LAVA_WE_SECRET")

url = 'https://engrossing-tachistoscopically-weston.ngrok-free.dev/wb'

# Данные для отправки
data = {
    "buyer": {"email": "7442008909@tg.com"},
    "amount": 5,
    "status": "completed",
    "product": {
        "id": "0da5aa56-6226-4f17-9194-8940edba0cd7",
        "title": "доступ до спільноти"
    },
    "currency": "USD",
    "clientUtm": {
        "utm_source": "google",
        "utm_campaign": "summer_sale"
    },
    "eventType": "payment.success",
    "timestamp": "2025-10-14T20:05:35Z",
    "contractId": "d214c68a-6a67-4b91-acfe-fc48852c6b7a",
    "errorMessage": ""
}

# Заголовки
headers = {
    "X-Api-Key": WEBHOOK_SECRET
}

# Отправка POST-запроса с заголовками
response = requests.post(url, json=data, headers=headers)

# Вывод ответа сервера
print("Status Code:", response.status_code)
print("Response Body:", response.text)
