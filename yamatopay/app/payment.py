import os
from lava_top_sdk import LavaClient, LavaClientConfig, Currency, PaymentMethod, LogLevel
from lava_top_sdk import APIError, SubscriptionNotFoundError, SubscriptionValidationError
import logging
from dotenv import load_dotenv
from app.util import read_json_payment

load_dotenv()
LAVA_SECRET_KEY = os.getenv("LAVA_SECRET_KEY")
LAVA_PROJECT_ID = os.getenv("LAVA_PROJECT_ID")
LAVA_WE_SECRET= os.getenv("LAVA_WE_SECRET")
#id2 = "ceea6aa2-100a-4ee6-8f30-4693ded4ea92"


config = LavaClientConfig(
        api_key=LAVA_SECRET_KEY,
        env='production',
        webhook_secret_key=LAVA_WE_SECRET,
        logging_level=LogLevel.DEBUG
        )

param = read_json_payment()

def get_url(id_tg:int, itype:int, price:float):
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

