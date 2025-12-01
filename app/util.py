import json
import logging
from datetime import datetime, timedelta
import datetime
import os

def read_json_payment():
    file_path = "payment.json"
    try:
        with open(file_path, "r", encoding="utf-8") as stream:
            data = json.load(stream)
    except Exception as e:
        logging.error(f" read {file_path} from payment method - {e}")
        data = None
    return data

def append_to_regulated_file(text):
    today = datetime.date.today()
    year = today.year
    month = today.month
    day = today.day
    folder_path = os.path.expanduser( "~/tbot/log/")

    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

    if day < 15:
        filename = f"{year}_{month:02d}_i.txt"
    else:
        filename = f"{year}_{month:02d}_ii.txt"
    full_p = os.path.join(folder_path, filename)
    
    with open(full_p, 'a', encoding='utf-8') as file:
        file.write(text + '\n')

def load_settings():
    with open("settings.json", "r", encoding="utf-8") as stream:
        settings_data = json.load(stream)
    return settings_data

