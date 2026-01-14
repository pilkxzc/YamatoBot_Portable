"""
🛠️ Console Fix Utility
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Утиліта для запобігання зависання консолі Windows
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import sys
import os
import ctypes
import threading
import time
import logging
from datetime import datetime

# Встановлюємо UTF-8 для всього Python процесу
if sys.platform == "win32":
    # Встановлюємо UTF-8 для stdout/stderr
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')
    
    # Встановлюємо UTF-8 для консолі Windows
    try:
        ctypes.windll.kernel32.SetConsoleOutputCP(65001)  # UTF-8
        ctypes.windll.kernel32.SetConsoleCP(65001)  # UTF-8
    except:
        pass
    
    # Встановлюємо змінну середовища для Python
    os.environ['PYTHONIOENCODING'] = 'utf-8'

# Налаштовуємо logging з UTF-8
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

def disable_console_interaction():
    """
    Повністю відключає взаємодію з консоллю Windows
    для запобігання зависання боту при натисканні клавіш
    """
    try:
        if sys.platform == "win32":
            from ctypes import wintypes
            
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-10)  # STD_INPUT_HANDLE
            
            # Отримуємо поточний режим консолі
            mode = wintypes.DWORD()
            kernel32.GetConsoleMode(handle, ctypes.byref(mode))
            
            # Відключаємо всі режими введення:
            # ENABLE_QUICK_EDIT_MODE (0x0040) - швидке редагування
            # ENABLE_INSERT_MODE (0x0020) - режим вставки
            # ENABLE_MOUSE_INPUT (0x0010) - ввід миші
            # ENABLE_ECHO_INPUT (0x0004) - відлуння введення
            # ENABLE_LINE_INPUT (0x0002) - лінійний ввід
            new_mode = mode.value & ~(0x0040 | 0x0020 | 0x0010 | 0x0004 | 0x0002)
            
            # Встановлюємо новий режим
            result = kernel32.SetConsoleMode(handle, new_mode)
            
            if result:
                print("✅ Console interaction disabled successfully")
                print("ℹ️  Bot will not hang when console is clicked or keys are pressed")
            else:
                print("⚠️ Warning: Could not disable console interaction")
                
    except Exception as e:
        print(f"❌ Error disabling console interaction: {e}")

def clear_input_buffer():
    """Очищає буфер введення консолі"""
    try:
        if sys.platform == "win32":
            import msvcrt
            while msvcrt.kbhit():
                msvcrt.getch()
    except:
        pass

def monitor_console():
    """Моніторинг стану консолі в фоновому режимі"""
    def monitor():
        while True:
            try:
                # Очищаємо буфер введення кожні 5 секунд
                clear_input_buffer()
                time.sleep(5)
            except:
                break
    
    # Запускаємо в фоновому потоці
    monitor_thread = threading.Thread(target=monitor, daemon=True)
    monitor_thread.start()
    print("🔄 Console buffer monitor started")

def setup_stable_console():
    """
    Повна настройка стабільної консолі
    """
    print("🛠️ Setting up stable console environment...")
    print(f"⏰ Time: {datetime.now().strftime('%H:%M:%S')}")
    
    # Відключаємо взаємодію з консоллю
    disable_console_interaction()
    
    # Запускаємо моніторинг
    monitor_console()
    
    print("✅ Console setup complete - bot should not hang")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

if __name__ == "__main__":
    setup_stable_console()
    
    # Тестування - запускаємо нескінченний цикл
    try:
        print("🧪 Testing console stability...")
        print("⚠️  Try clicking in console or pressing keys")
        print("📍 Press Ctrl+C to exit")
        
        counter = 0
        while True:
            print(f"💓 Heartbeat {counter}: {datetime.now().strftime('%H:%M:%S')}")
            counter += 1
            time.sleep(2)
            
    except KeyboardInterrupt:
        print("\n✅ Console test completed successfully!")