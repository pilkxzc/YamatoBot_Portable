### Загальні відомості:
- повинен правцювати redis з портом 6379(стандартним)
    'docker run -d --name redis-serv -p 6379:6379 redis

налаштування систами:
 ./settings.json

```
    "admin_id":[] - ті хто мають доступ до адмінки (телеграм айді)
	"group_id":[-1003152454452] - групаякій надають доступ
	"admin_receiver":[] - телеграм айді(адміни) яким приходять повідомлення(закінчення сроку дії та видалення з системи)
```
##### платіжна інформація
./payment.json

{
		"name":"Тестовий тариф, що виходить 5$",  - інфяормація яка висвітлюється в боті меню
		"url":"https://we.w1",   - непотрібна, але в майбутньому можливо +
		"id":"ceea6aa2-100a-4ee6-8f30-4693ded4ea92",  - унікальний кол продукту для lava_top
		"cost":5,  - ціна продукту
		"days":10, - кількість днів
		"type": 0 - унікальний ідентифікатор(int)
}

головний сісюрний файл нашалшувань -  '.env'
ttoken="" - telegram token
oai_token="" - open_ai token
LAVA_SECRET_KEY="za5PKfkTaBbEt4vu5N2TRADiMpGWVHAzDIbjpYFn56ansWFNCcqxU1BPK050SwAE"
LAVA_PROJECT_ID="0da5aa56-6226-4f17-9194-8940edba0cd7"
LAVA_WE_SECRET="POKd0193isdkfo12eodkf"


DISCORD_TOKEN = '' - discord token
DISCORD_CHANNEL_ID = 1428393166758744077 
WALLET="TJ22qz2AGLQX5dM6yuRTuWvhH6YgMbppN4"
TRON_GRID="c24c0d3c-b3f7-469e-914e-13ccdeff543d"

#### Init:
```
    install uv(не обовязково, просто краще працює. можна стандартними  pip):
    curl -LsSf https://astral.sh/uv/install.sh | sh
    uv python install 3.12.9
    uv init
    uv run main.py
    source .venv/bin/activate
    uv pip install -r requirements.txt
```
примітка: файл requirements -  дуже "избыточный" краще пакети добаляти руками(можу зробити інший при потребі)

- для платіжної системи повинен працювати webhook. або відкритий порт 8000 + SSL, або ngrok http 8000
самі скрипт запускаємо під uvucorn:
    $uvicorn  ./service/serv2:app 8000

#################################################################################

- головний запуск ботів:

```
   uv run  ./bot.py
   uv run  ./discord/dis_bot.py
```
##### тестова мережа та mainet перемикається в боті:
./app/trackerusdt.py:
class TRC20PaymentTracker:

 # test
 self.base_url = "https://nile.trongrid.io"
 # mainnet
 self.base_url = "https://api.trongrid.io"

###### бот пише логи(чати  OpenAI) в файли в папці:
~/tbot/log

** Нові Id product lava парсимо: ** 
`./service/get_product_id.py`


якщо необхідно це все можу сконфігорувати в докер-компос 
