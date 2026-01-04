# ⚡ YAMATO BOT - ШВИДКИЙ СТАРТ

## 🚀 За 3 хвилини до запуску!

### Крок 1: Перевірка Python
```bash
python --version
```
Має бути **3.10+**. Якщо ні → [завантажити Python](https://www.python.org/downloads/)

### Крок 2: Створіть `.env` файл
Створіть файл `.env` в корені проекту:
```env
ttoken=YOUR_TELEGRAM_BOT_TOKEN
ttoken_payment=YOUR_PAYMENT_BOT_TOKEN
discord_token=YOUR_DISCORD_BOT_TOKEN
```

**Де взяти токени:**
- Telegram: [@BotFather](https://t.me/BotFather)
- Discord: [Discord Developer Portal](https://discord.com/developers/applications)

### Крок 3: Запуск!

**Windows:**
```bash
start_yamato.bat
```

**Linux/Mac:**
```bash
python launcher.py
```

### Крок 4: Оберіть режим
```
[1] 🤖 Основний режим - всі боти разом
[2] 👁️  Супервізор - з авто-рестартом
```

## ✅ Готово!

Боти запущені та працюють!

---

## 🆘 Проблеми?

### "Conflict: terminated by other getUpdates"
Інший процес бота вже запущений. Знайдіть та зупиніть:
```bash
tasklist | findstr python    # Windows
ps aux | grep python          # Linux/Mac
```

### "Module not found"
Встановіть залежності:
```bash
pip install -r requirements.txt
```

### "Token not found"
Перевірте файл `.env` - він має бути в корені проекту

---

## 📚 Детальна Документація
Дивіться [SETUP_GUIDE.md](SETUP_GUIDE.md) для повної інформації

---

**Швидка допомога:**
1. Запустіть `python launcher.py`
2. Виберіть `[3] Перевірка статусу`
3. Подивіться що не так

**Все працює?** 🎉 Вітаємо! Тепер можна налаштовувати функціонал.
