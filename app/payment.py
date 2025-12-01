import os
from lava_top_sdk import LavaClient, LavaClientConfig, Currency, PaymentMethod, LogLevel
from lava_top_sdk import APIError, SubscriptionNotFoundError, SubscriptionValidationError
import logging
from dotenv import load_dotenv
from app.util import read_json_payment

load_dotenv()

# Environment variables
LAVA_SECRET_KEY = os.getenv("LAVA_SECRET_KEY")
LAVA_PROJECT_ID = os.getenv("LAVA_PROJECT_ID")
LAVA_WE_SECRET = os.getenv("LAVA_WE_SECRET")

param = read_json_payment()

def get_url(id_tg: int, itype: int, price: float):
    # Guard: if Lava credentials are not configured, return empty URL instead of crashing on import
    if not LAVA_SECRET_KEY or not LAVA_WE_SECRET:
        logging.warning("Lava credentials are missing; returning empty payment URL. Set LAVA_SECRET_KEY and LAVA_WE_SECRET in .env")
        return {"id": 0, "url": ""}

    # Build client config lazily to avoid import-time exceptions
    config = LavaClientConfig(
        api_key=LAVA_SECRET_KEY,
        env='production',
        webhook_secret_key=LAVA_WE_SECRET,
        logging_level=LogLevel.DEBUG
    )
    client = LavaClient(config)
    mail = f"{id_tg}@yamato.com"
    id_product = next((x["id"] for x in param if int(x["type"]) == itype), None)
    if id_product is None:
        return {
            "id": 0,
            "url": ""
            }
    try:
        payment = client.create_one_time_payment(
            email=mail,
            offer_id=id_product,
            currency=Currency.USD,
            payment_method=PaymentMethod.UNLIMINT,
            utm_source="google",
            utm_campaign="summer_sale"
        )
    except Exception as e:
        logging.error(e)
        return {"id":0, "url":""}
    return {
            "id": payment.id,
            "url": payment.paymentUrl
            }

