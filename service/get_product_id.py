import os
from lava_top_sdk import LavaClient, LavaClientConfig, Currency, PaymentMethod, LogLevel
from lava_top_sdk import APIError, SubscriptionNotFoundError, SubscriptionValidationError

from dotenv import load_dotenv
load_dotenv()
#import asyncio
# Инициализация клиента Lava
LAVA_SECRET_KEY = os.getenv("LAVA_SECRET_KEY")
LAVA_PROJECT_ID = os.getenv("LAVA_PROJECT_ID")
LAVA_WE_SECRET= os.getenv("LAVA_WE_SECRET")


config = LavaClientConfig(
        api_key=LAVA_SECRET_KEY,
        env='production',
        webhook_secret_key=LAVA_WE_SECRET,
        logging_level=LogLevel.DEBUG
        )

client = LavaClient(config)


def parse():
    rez = client.get_products()
    print("\n\n")
    for x in rez:
        print(x.offers[0].id)
        print(x.offers[0].name)
        print(x.offers[0].prices[1])
        print("_"*20)


if __name__=="__main__":
    parse()

