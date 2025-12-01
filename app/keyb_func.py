from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
import logging
import json
from app.util import read_json_payment

plan_list = ["тариф1 ", "тариф2", "тариф3"]

# def read_json_payment():
#     file_path = "payment.json"
#     try:
#         with open(file_path, "r", encoding="utf-8") as stream:
#             data = json.load(stream)
#     except Exception as e:
#         logging.error(f" read {file_path} from payment method - {e}")
#         data = None
#     return data


async def keyb_pay():
    keyboar = InlineKeyboardBuilder()
    plan_list = read_json_payment()
    if plan_list is None:
        return None
    for x in plan_list:
        keyboar.add(InlineKeyboardButton(text = x['name'],  callback_data=f"case_{x['type']}"))
    return keyboar.adjust(1).as_markup()

