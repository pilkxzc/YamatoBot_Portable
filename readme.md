# 🤖 Yamato Bot

Telegram бот з воронкою продажів, платежами та інтеграцією OpenAI.

## 🚀 Швидкий старт

**Найпростіший спосіб - Docker (рекомендовано):**

1. Перевірте Docker: `.\check-docker.ps1`
2. Налаштуйте `.env`: `copy .env.example .env`
3. Запустіть: `.\docker.ps1 start`

📖 Детальна інструкція: [FIRST_RUN.md](FIRST_RUN.md)

---

## 📚 Документація

- 📖 [FIRST_RUN.md](FIRST_RUN.md) - перший запуск за 5 хвилин
- 🐳 [README_DOCKER.md](README_DOCKER.md) - повна документація Docker
- ⚡ [QUICKSTART.md](QUICKSTART.md) - швидкий старт
- 🚢 [DEPLOYMENT.md](DEPLOYMENT.md) - розгортання на production
- 📋 [DOCKER_SETUP_SUMMARY.md](DOCKER_SETUP_SUMMARY.md) - огляд Docker setup

---

## 🎯 Можливості

- ✅ Telegram бот з воронкою продажів
- ✅ Інтеграція з OpenAI для AI відповідей
- ✅ Платіжна система (Lava, USDT TRC20)
- ✅ Адмін панель
- ✅ Управління підписками
- ✅ Автоматичні нагадування
- ✅ Discord інтеграція (опціонально)
- ✅ Redis для кешування
- ✅ SQLite/PostgreSQL база даних

---

## 💻 Вимоги

**Для Docker (рекомендовано):**
- Docker Desktop (Windows/Mac) або Docker Engine (Linux)
- Docker Compose 2.0+

**Для ручного запуску:**
- Python 3.11+
- Redis 7+
- UV або pip

---

## ⚙️ Загальні відомості

### Redis
- Повинен працювати Redis з портом 6379 (стандартний)
- Docker автоматично запускає Redis
- Або вручну: `docker run -d --name redis-serv -p 6379:6379 redis`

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
WALLET="TAfNkqawi5CYo5F9rkUEEBCvZMPKLtXPoV"
TRON_GRID="c24c0d3c-b3f7-469e-914e-13ccdeff543d"

#### Init:
```
    install uv(не обовязково, просто краще працює. можна стандартними  pip):
    curl -LsSf https://astral.sh/uv/install.sh | sh
    uv python install 3.12.9
    uv init
    uv pip install -r requirements.txt
    # (Linux/macOS) якщо потрібен ручний активатор віртуального середовища
    source .venv/bin/activate
```

##### Windows (PowerShell):

1) Додайте uv у PATH для поточної сесії (після інсталяції інсталятор радить це):

```powershell
$env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
uv --version
```

2) Встановіть Python 3.12.9 через uv:

```powershell
uv python install 3.12.9
```

3) Створіть локальне середовище та встановіть залежності:

```powershell
uv venv
.\.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
```

4) Запуск скриптів (приклади):

```powershell
uv run .\bot.py
uv run .\discord\dis_bot.py
```
примітка: файл requirements -  дуже "избыточный" краще пакети добаляти руками(можу зробити інший при потребі)

- для платіжної системи повинен працювати webhook: або відкритий порт 8000 + SSL, або `ngrok http 8000`.
- сервіс webhook запускаємо через uvicorn:

```powershell
uv run -m uvicorn service.serv2:app --host 0.0.0.0 --port 8000
```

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


---

## 🐳 Запуск через Docker (рекомендовано)

Найпростіший спосіб запустити проект - використовувати Docker. Детальна документація: [README_DOCKER.md](README_DOCKER.md)

### Швидкий старт з Docker:

1. Створіть файл `.env` на основі `.env.example`:
```powershell
copy .env.example .env
```

2. Відредагуйте `.env` та додайте свої ключі

3. Запустіть проект:
```powershell
# Windows PowerShell
.\docker.ps1 start

# Linux/Mac
./docker.sh start

# Або через docker-compose
docker-compose up -d
```

4. Переглянути логи:
```powershell
.\docker.ps1 logs
# або
docker-compose logs -f telegram_bot
```

### Доступні команди (Windows):
```powershell
.\docker.ps1 start      # Запустити сервіси
.\docker.ps1 stop       # Зупинити сервіси
.\docker.ps1 restart    # Перезапустити
.\docker.ps1 logs       # Переглянути логи
.\docker.ps1 status     # Статус контейнерів
.\docker.ps1 update     # Оновити та перезапустити
```

---

## 📦 Ручна установка (без Docker)

Якщо не хочете використовувати Docker, можна запустити вручну:

#### Файл `.env` (безпека)

Головний файл налаштувань з секретами — `.env`. Не комітьте реальні ключі у репозиторій. Створіть свій `.env` на основі прикладу нижче.

Можна орієнтуватися на шаблон: `.env.example`.

Зверніть увагу: назви змінних чутливі до регістру (case-sensitive) і повинні відповідати коду:
- ttoken — Telegram Bot Token (використовується у `bot.py`)
- oai_token — OpenAI API key (використовується у `app/generators.py`)
- DISCORD_TOKEN, DISCORD_CHANNEL_ID — Discord бот
- LAVA_SECRET_KEY, LAVA_PROJECT_ID, LAVA_WE_SECRET — платежі Lava
