"""
🛠️ Console Fix Utility
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Утиліта для запобігання зависання консолі Windows
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import sys
import ctypes
import threading
import time
from datetime import datetime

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
                print("[OK] Console interaction disabled successfully")
                print("ℹ️  Bot will not hang when console is clicked or keys are pressed")
            else:
                print("[WARNING] Warning: Could not disable console interaction")
                
    except Exception as e:
        print(f"[ERROR] Error disabling console interaction: {e}")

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
    print("[SYNC] Console buffer monitor started")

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
    
    print("[OK] Console setup complete - bot should not hang")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

if __name__ == "__main__":
    setup_stable_console()
    
    # Тестування - запускаємо нескінченний цикл
    try:
        print("🧪 Testing console stability...")
        print("[WARNING]  Try clicking in console or pressing keys")
        print("📍 Press Ctrl+C to exit")
        
        counter = 0
        while True:
            print(f"💓 Heartbeat {counter}: {datetime.now().strftime('%H:%M:%S')}")
            counter += 1
            time.sleep(2)
            
    except KeyboardInterrupt:
        print("\n[OK] Console test completed successfully!")