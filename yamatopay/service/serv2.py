from fastapi import FastAPI, Request, Header, HTTPException, status
import redis.asyncio as redis
import hmac
import hashlib
import json
import os
import logging
from dotenv import load_dotenv
from app.redis_client import create_redis_client
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
load_dotenv()
app = FastAPI()

WEBHOOK_SECRET = os.getenv("LAVA_WE_SECRET")  # Ваш ключ для подписи вебхуков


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
    tg_id_raw = data["buyer"].get("email", "").split("@")[0]
    try:
        tg_id = int(tg_id_raw)
    except Exception:
        tg_id = tg_id_raw  # fallback to string
    price = data.get("amount")
    status = data.get("status")
    print(f"tg_id = {tg_id}, price = {price}, status = {status}")
    # Обрабатываем уведомление
    await process_webhook_notification(tg_id, price, status)
    
    return {"status": "ok"}

async def process_webhook_notification(tg_id, price, status):
    redis_client = await create_redis_client()
    try:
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
    finally:
        try:
            await redis_client.close()
        except Exception:
            pass

