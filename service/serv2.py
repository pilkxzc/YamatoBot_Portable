from fastapi import FastAPI, Request, Header, HTTPException, status
import sys
from pathlib import Path

# Ensure repository root is on sys.path so `from app...` imports work when
# running this script from the `service/` directory.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.redis_client import create_redis_client
import hmac
import hashlib
import json
import os
import logging
from dotenv import load_dotenv
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
load_dotenv()
app = FastAPI()

WEBHOOK_SECRET = os.getenv("LAVA_WE_SECRET")  # Ваш ключ для подписи вебхуков


import os

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")
REDIS_PAYMENT_CHANNEL = "payment_notifications"



@app.post("/wb")
async def webhook(request: Request):
    # Получаем сырые байты тела запроса для проверки подписи
    raw_body = await request.body()
    x_api_key = request.headers.get("X-Api-Key","")
    # Логируем сырые данные для отладки
    print(f"Received raw body: {raw_body.decode()}")
    print(f"Received X-Api-Key header: {x_api_key}")

    # Проверяем подпись, если секрет задан
    if x_api_key != WEBHOOK_SECRET:
        print("Signature verification failed!")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature")

    print("Verification OK") 
    try:
        data = json.loads(raw_body)
    except json.JSONDecodeError as e:
        print(f"JSON decode error: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON")
    
    print(f"Parsed data: {data}")
    tg_id = data["buyer"]["email"].split("@")[0]
    price = data["amount"]
    status = data["status"]
    print(f"tg_id = {tg_id}, price = {price}, status = {status}")
    # Обрабатываем уведомление
    await process_webhook_notification(tg_id, price, status)
    
    return {"status": "ok"}

async def process_webhook_notification(tg_id, price, status):
    redis_client = await create_redis_client()
    notification = {
        "type": "payment_update",
        "tg_id": tg_id,
        "payment_id": 234,
        "status": status,
        "amount": price
    }
    await redis_client.publish(
        REDIS_PAYMENT_CHANNEL,
        json.dumps(notification)
        )
    logger.info("Notification sent to Redis for user ")


if __name__ == '__main__':
    # Allow running the webhook service directly for local testing:
    # python serv2.py
    try:
        import uvicorn
    except Exception:
        print("uvicorn is not installed. Install requirements or run via uvicorn: uvicorn service.serv2:app --reload")
        raise

    host = os.getenv('WEBHOOK_HOST', '0.0.0.0')
    port = int(os.getenv('WEBHOOK_PORT', '8000'))
    print(f"Starting webhook service on {host}:{port}")
    uvicorn.run('service.serv2:app', host=host, port=port, log_level='info')

