"""
[START] YAMATO BOT ECOSYSTEM LAUNCHER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Універсальний запуск всієї екосистеми ботів
З LIVE ЛОГАМИ та моніторингом
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import subprocess
import sys
import os
import time
import threading
import queue
from pathlib import Path
from datetime import datetime
import json
import re

# Colorama для кольорового виводу
try:
    from colorama import Fore, Back, Style, init
    init(autoreset=True)
    COLORAMA_AVAILABLE = True
except ImportError:
    COLORAMA_AVAILABLE = False
    # Заглушки якщо colorama не встановлена
    class Fore:
        CYAN = RED = GREEN = YELLOW = WHITE = MAGENTA = BLUE = ""
    class Style:
        BRIGHT = RESET_ALL = ""

REPO_ROOT = Path(__file__).parent
MAIN_PY = REPO_ROOT / 'main.py'
SUPERVISOR_PY = REPO_ROOT / 'supervisor.py'
REQUIREMENTS = REPO_ROOT / 'requirements.txt'
ENV_FILE = REPO_ROOT / '.env'


def print_header():
    """Виводить заголовок"""
    print(f"\n{Fore.MAGENTA}{Style.BRIGHT}{'=' * 70}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{Style.BRIGHT}[START] YAMATO BOT ECOSYSTEM LAUNCHER{Style.RESET_ALL}")
    print(f"{Fore.MAGENTA}{Style.BRIGHT}{'=' * 70}{Style.RESET_ALL}\n")
    print(f"{Fore.WHITE}⏰ Запуск: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Style.RESET_ALL}\n")


def check_python():
    """Перевіряє версію Python"""
    print(f"{Fore.CYAN}🔍 Перевірка Python...{Style.RESET_ALL}")
    
    version = sys.version_info
    print(f"   [OK] Python {version.major}.{version.minor}.{version.micro}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print(f"{Fore.RED}   [ERROR] ПОМИЛКА: Потрібен Python 3.10 або вище!{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}   📥 Завантажте з: https://www.python.org/downloads/{Style.RESET_ALL}")
        return False
    
    return True


def check_env_file():
    """Перевіряє наявність .env файлу"""
    print(f"\n{Fore.CYAN}🔍 Перевірка .env файлу...{Style.RESET_ALL}")
    
    if not ENV_FILE.exists():
        print(f"{Fore.RED}   [ERROR] Файл .env не знайдено!{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}   📝 Створіть файл .env з наступними параметрами:{Style.RESET_ALL}")
        print(f"{Fore.WHITE}      ttoken=YOUR_TELEGRAM_BOT_TOKEN{Style.RESET_ALL}")
        print(f"{Fore.WHITE}      ttoken_payment=YOUR_PAYMENT_BOT_TOKEN (опціонально){Style.RESET_ALL}")
        print(f"{Fore.WHITE}      discord_token=YOUR_DISCORD_BOT_TOKEN (опціонально){Style.RESET_ALL}")
        return False
    
    print(f"   [OK] Файл .env знайдено")
    
    # Перевіряємо основні токени
    from dotenv import load_dotenv
    load_dotenv()
    
    ttoken = os.getenv("ttoken")
    if not ttoken:
        print(f"{Fore.YELLOW}   [WARNING]  Токен Telegram (ttoken) не знайдено в .env{Style.RESET_ALL}")
        return False
    
    print(f"   [OK] Telegram токен знайдено")
    return True


def check_dependencies():
    """Перевіряє встановлені залежності"""
    print(f"\n{Fore.CYAN}🔍 Перевірка залежностей...{Style.RESET_ALL}")
    
    required_packages = [
        'aiogram',
        'aiosqlite',
        'python-dotenv',
        'colorama',
        'psutil',
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"   [OK] {package}")
        except ImportError:
            print(f"   [ERROR] {package} - НЕ ВСТАНОВЛЕНО")
            missing.append(package)
    
    if missing:
        print(f"\n{Fore.YELLOW}[WARNING]  Відсутні пакети: {', '.join(missing)}{Style.RESET_ALL}")
        
        if REQUIREMENTS.exists():
            print(f"\n{Fore.CYAN}📦 Встановлюю залежності...{Style.RESET_ALL}")
            result = subprocess.run(
                [sys.executable, '-m', 'pip', 'install', '-r', str(REQUIREMENTS)],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                print(f"{Fore.GREEN}[OK] Залежності успішно встановлено!{Style.RESET_ALL}")
                return True
            else:
                print(f"{Fore.RED}[ERROR] Помилка встановлення залежностей:{Style.RESET_ALL}")
                print(result.stderr)
                return False
        else:
            print(f"{Fore.RED}[ERROR] Файл requirements.txt не знайдено!{Style.RESET_ALL}")
            return False
    
    return True


def check_database():
    """Перевіряє базу даних"""
    print(f"\n{Fore.CYAN}🔍 Перевірка бази даних...{Style.RESET_ALL}")
    
    db_file = REPO_ROOT / 'db.sqlite3'
    
    if db_file.exists():
        size_mb = db_file.stat().st_size / 1024 / 1024
        print(f"   [OK] База даних знайдена ({size_mb:.2f} MB)")
    else:
        print(f"   ℹ️  База даних буде створена автоматично")
    
    return True


def show_menu():
    """Показує меню вибору режиму запуску"""
    print(f"\n{Fore.CYAN}{'─' * 70}{Style.RESET_ALL}")
    print(f"{Fore.WHITE}{Style.BRIGHT}[TARGET] ОБЕРІТЬ РЕЖИМ ЗАПУСКУ:{Style.RESET_ALL}\n")
    print(f"{Fore.GREEN}[1]{Style.RESET_ALL} 🤖 Основний режим (main.py)")
    print(f"    Запускає всі 3 боти: Telegram Main, Discord, YamatoPay")
    print()
    print(f"{Fore.GREEN}[2]{Style.RESET_ALL} 👁️  Режим супервізора (supervisor.py)")
    print(f"    Автоматичний перезапуск кожні 6 годин + моніторинг")
    print()
    print(f"{Fore.GREEN}[3]{Style.RESET_ALL} [STATS] Перевірка статусу")
    print(f"    Показує інформацію про систему")
    print()
    print(f"{Fore.YELLOW}[0]{Style.RESET_ALL} 🚪 Вихід")
    print(f"{Fore.CYAN}{'─' * 70}{Style.RESET_ALL}")
    
    while True:
        try:
            choice = input(f"\n{Fore.WHITE}Ваш вибір: {Style.RESET_ALL}").strip()
            if choice in ['0', '1', '2', '3']:
                return choice
            print(f"{Fore.RED}[ERROR] Невірний вибір! Введіть 0, 1, 2 або 3{Style.RESET_ALL}")
        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}👋 Вихід...{Style.RESET_ALL}")
            return '0'


def run_main():
    """Запускає main.py з live логами"""
    print(f"\n{Fore.GREEN}{'=' * 70}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}{Style.BRIGHT}[START] ЗАПУСК ОСНОВНОГО РЕЖИМУ З LIVE ЛОГАМИ{Style.RESET_ALL}")
    print(f"{Fore.GREEN}{'=' * 70}{Style.RESET_ALL}\n")
    print(f"{Fore.CYAN}📍 Запускаються всі боти одночасно...{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}[INFO] Натисніть Ctrl+C для зупинки{Style.RESET_ALL}\n")
    print(f"{Fore.CYAN}{'─' * 70}{Style.RESET_ALL}\n")
    
    try:
        # Запуск процесу з live output
        process = subprocess.Popen(
            [sys.executable, str(MAIN_PY)],
            cwd=str(REPO_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='replace',
            bufsize=1,
            universal_newlines=True
        )
        
        # Читання output в реальному часі з кольорами
        for line in iter(process.stdout.readline, ''):
            if not line:
                break
            
            # Кольорове форматування
            formatted_line = _format_log_line(line.rstrip())
            print(formatted_line, flush=True)
        
        # Чекаємо завершення
        process.wait()
        
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}🛑 Зупинка через Ctrl+C...{Style.RESET_ALL}")
        try:
            process.terminate()
            process.wait(timeout=10)
        except:
            process.kill()
    except Exception as e:
        print(f"\n{Fore.RED}[ERROR] Помилка запуску: {e}{Style.RESET_ALL}")


def run_supervisor():
    """Запускає supervisor.py з live логами"""
    print(f"\n{Fore.GREEN}{'=' * 70}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}{Style.BRIGHT}👁️  ЗАПУСК РЕЖИМУ СУПЕРВІЗОРА З LIVE ЛОГАМИ{Style.RESET_ALL}")
    print(f"{Fore.GREEN}{'=' * 70}{Style.RESET_ALL}\n")
    print(f"{Fore.CYAN}📍 Моніторинг та автоматичний перезапуск кожні 6 годин...{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}[INFO] Натисніть Ctrl+C для зупинки{Style.RESET_ALL}\n")
    print(f"{Fore.CYAN}{'─' * 70}{Style.RESET_ALL}\n")
    
    try:
        # Запуск процесу з live output
        process = subprocess.Popen(
            [sys.executable, str(SUPERVISOR_PY)],
            cwd=str(REPO_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='replace',
            bufsize=1,
            universal_newlines=True
        )
        
        # Читання output в реальному часі
        for line in iter(process.stdout.readline, ''):
            if not line:
                break
            
            # Форматування (supervisor вже має кольори)
            print(line.rstrip(), flush=True)
        
        # Чекаємо завершення
        process.wait()
        
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}🛑 Зупинка супервізора через Ctrl+C...{Style.RESET_ALL}")
        try:
            process.terminate()
            process.wait(timeout=10)
        except:
            process.kill()
    except Exception as e:
        print(f"\n{Fore.RED}[ERROR] Помилка запуску супервізора: {e}{Style.RESET_ALL}")


def _format_log_line(line: str) -> str:
    """Форматує рядок логу з кольорами"""
    if not line:
        return line
    
    # Видаляємо ANSI коди якщо вони вже є
    ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
    line = ansi_escape.sub('', line)
    
    # Визначаємо тип повідомлення та застосовуємо кольори
    line_lower = line.lower()
    
    # Критичні помилки
    if 'error' in line_lower or 'critical' in line_lower or '[ERROR]' in line:
        return f"{Fore.RED}{Style.BRIGHT}🚨 {line}{Style.RESET_ALL}"
    
    # Попередження
    elif 'warning' in line_lower or 'warn' in line_lower or '[WARNING]' in line:
        return f"{Fore.YELLOW}[WARNING]  {line}{Style.RESET_ALL}"
    
    # Успішні операції
    elif any(marker in line for marker in ['[OK]', 'success', 'completed', 'ready']):
        return f"{Fore.GREEN}[OK] {line}{Style.RESET_ALL}"
    
    # Важлива інформація
    elif any(marker in line for marker in ['[START]', '[PAYMENT]', '🤖', '📡', 'starting', 'bot']):
        return f"{Fore.CYAN}{Style.BRIGHT}{line}{Style.RESET_ALL}"
    
    # Keep-alive статус
    elif '💓' in line or 'keep-alive' in line_lower:
        return f"{Fore.GREEN}{line}{Style.RESET_ALL}"
    
    # Синхронізація Supabase
    elif 'supabase' in line_lower or 'sync' in line_lower:
        return f"{Fore.MAGENTA}[SYNC] {line}{Style.RESET_ALL}"
    
    # Підключення/відключення
    elif 'connect' in line_lower or 'disconnect' in line_lower:
        return f"{Fore.BLUE}🔌 {line}{Style.RESET_ALL}"
    
    # Користувачі
    elif 'user' in line_lower and ('joined' in line_lower or 'left' in line_lower):
        return f"{Fore.CYAN}[USER] {line}{Style.RESET_ALL}"
    
    # Платежі
    elif 'payment' in line_lower or 'transaction' in line_lower:
        return f"{Fore.YELLOW}[MONEY] {line}{Style.RESET_ALL}"
    
    # DEBUG повідомлення
    elif 'debug' in line_lower:
        return f"{Fore.LIGHTBLACK_EX}🔍 {line}{Style.RESET_ALL}"
    
    # Звичайні INFO повідомлення
    elif 'info' in line_lower:
        return f"{Fore.WHITE}{line}{Style.RESET_ALL}"
    
    # Решта - без кольору
    else:
        return line


def show_status():
    """Показує статус системи"""
    print(f"\n{Fore.CYAN}{'=' * 70}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{Style.BRIGHT}[STATS] СТАТУС СИСТЕМИ{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'=' * 70}{Style.RESET_ALL}\n")
    
    # Перевірка файлів
    print(f"{Fore.WHITE}📁 Файли:{Style.RESET_ALL}")
    files = {
        'main.py': MAIN_PY,
        'supervisor.py': SUPERVISOR_PY,
        'bot.py': REPO_ROOT / 'bot.py',
        'yamatopay/bot.py': REPO_ROOT / 'yamatopay' / 'bot.py',
        'discord/dis_bot.py': REPO_ROOT / 'discord' / 'dis_bot.py',
        '.env': ENV_FILE,
        'db.sqlite3': REPO_ROOT / 'db.sqlite3',
    }
    
    for name, path in files.items():
        if path.exists():
            size = path.stat().st_size
            if size > 1024 * 1024:
                size_str = f"{size / 1024 / 1024:.2f} MB"
            elif size > 1024:
                size_str = f"{size / 1024:.2f} KB"
            else:
                size_str = f"{size} B"
            print(f"   [OK] {name:<25} ({size_str})")
        else:
            print(f"   [ERROR] {name:<25} НЕ ЗНАЙДЕНО")
    
    # Перевірка конфігурації
    print(f"\n{Fore.WHITE}⚙️  Конфігурація:{Style.RESET_ALL}")
    if ENV_FILE.exists():
        from dotenv import load_dotenv
        load_dotenv()
        
        tokens = {
            'Telegram Main': os.getenv('ttoken'),
            'Telegram Payment': os.getenv('ttoken_payment'),
            'Discord': os.getenv('discord_token'),
        }
        
        for name, token in tokens.items():
            if token:
                masked = token[:8] + '...' + token[-4:] if len(token) > 12 else '***'
                print(f"   [OK] {name:<20} {masked}")
            else:
                print(f"   [ERROR] {name:<20} НЕ НАЛАШТОВАНО")
        
        # Перевірка Supabase
        print(f"\n{Fore.WHITE}🔗 Supabase:{Style.RESET_ALL}")
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_KEY')
        supabase_sync = os.getenv('ENABLE_SUPABASE_SYNC', 'false').lower() == 'true'
        
        if supabase_url:
            print(f"   [OK] URL: {supabase_url}")
        else:
            print(f"   [ERROR] URL: НЕ НАЛАШТОВАНО")
        
        if supabase_key:
            masked_key = supabase_key[:15] + '...' + supabase_key[-10:]
            print(f"   [OK] Key: {masked_key}")
        else:
            print(f"   [ERROR] Key: НЕ НАЛАШТОВАНО")
        
        status_icon = "[OK]" if supabase_sync else "[ERROR]"
        status_text = "УВІМКНЕНО" if supabase_sync else "ВИМКНЕНО"
        print(f"   {status_icon} Sync: {status_text}")
    
    # Читання status.json якщо є
    status_file = REPO_ROOT / 'status.json'
    if status_file.exists():
        try:
            with open(status_file, 'r', encoding='utf-8') as f:
                status_data = json.load(f)
            
            print(f"\n{Fore.WHITE}[STATS] Останній статус ботів:{Style.RESET_ALL}")
            timestamp = status_data.get('timestamp', 'Невідомо')
            print(f"   Оновлено: {timestamp}")
            
            if 'main.py' in status_data:
                main_status = status_data['main.py'].get('status', 'Невідомо')
                uptime = status_data['main.py'].get('uptime_seconds', 0)
                print(f"   main.py: {main_status} (uptime: {uptime}s)")
            
            if 'yamatopay/bot.py' in status_data:
                pay_status = status_data['yamatopay/bot.py'].get('status', 'Невідомо')
                uptime = status_data['yamatopay/bot.py'].get('uptime_seconds', 0)
                print(f"   yamatopay: {pay_status} (uptime: {uptime}s)")
                
        except Exception as e:
            print(f"\n{Fore.YELLOW}[WARNING]  Не вдалось прочитати status.json: {e}{Style.RESET_ALL}")
    
    print(f"\n{Fore.CYAN}{'─' * 70}{Style.RESET_ALL}")
    input(f"\n{Fore.WHITE}Натисніть Enter для продовження...{Style.RESET_ALL}")


def main():
    """Головна функція"""
    print_header()
    
    # Перевірки
    checks = [
        ("Python версія", check_python),
        (".env файл", check_env_file),
        ("Залежності", check_dependencies),
        ("База даних", check_database),
    ]
    
    all_ok = True
    for name, check_func in checks:
        if not check_func():
            all_ok = False
            print(f"\n{Fore.RED}[ERROR] Помилка перевірки: {name}{Style.RESET_ALL}")
            break
    
    if not all_ok:
        print(f"\n{Fore.RED}{'=' * 70}{Style.RESET_ALL}")
        print(f"{Fore.RED}{Style.BRIGHT}⛔ ЗАПУСК НЕМОЖЛИВИЙ{Style.RESET_ALL}")
        print(f"{Fore.RED}{'=' * 70}{Style.RESET_ALL}")
        print(f"\n{Fore.YELLOW}Виправте помилки та спробуйте знову{Style.RESET_ALL}\n")
        input(f"{Fore.WHITE}Натисніть Enter для виходу...{Style.RESET_ALL}")
        return
    
    print(f"\n{Fore.GREEN}{'=' * 70}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}{Style.BRIGHT}[OK] ВСІ ПЕРЕВІРКИ ПРОЙДЕНО{Style.RESET_ALL}")
    print(f"{Fore.GREEN}{'=' * 70}{Style.RESET_ALL}")
    
    # Головний цикл меню
    while True:
        choice = show_menu()
        
        if choice == '0':
            print(f"\n{Fore.CYAN}👋 До побачення!{Style.RESET_ALL}\n")
            break
        elif choice == '1':
            run_main()
        elif choice == '2':
            run_supervisor()
        elif choice == '3':
            show_status()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n{Fore.YELLOW}👋 Вихід через Ctrl+C{Style.RESET_ALL}\n")
    except Exception as e:
        print(f"\n\n{Fore.RED}[ERROR] Критична помилка: {e}{Style.RESET_ALL}\n")
        import traceback
        traceback.print_exc()
