"""
Yamato Bots Launcher
==========================================
Запуск ботів з повною захистом від зависання консолі
==========================================
"""

import subprocess
import sys
import os
import time
from datetime import datetime

# Fix encoding for Windows
if sys.platform == "win32":
    os.system('chcp 65001 >nul 2>&1')
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except:
        pass

def safe_print(text):
    """Safe printing with encoding fallback"""
    try:
        print(text)
    except UnicodeEncodeError:
        # Fallback to ASCII with replacement
        safe_text = text.encode('ascii', errors='replace').decode('ascii')
        print(safe_text)

def main():
    safe_print("[LAUNCHER] Yamato Bots Launcher")
    safe_print("==========================================")
    safe_print(f"[TIME] Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    safe_print("")
    
    # Check for required files
    if not os.path.exists("main.py"):
        safe_print("[ERROR] main.py not found!")
        return
        
    if not os.path.exists("console_fix.py"):
        safe_print("[ERROR] console_fix.py not found!")
        return
    
    safe_print("[OK] All files found")
    safe_print("")
    
    try:
        safe_print("[START] Starting Yamato Bot Ecosystem...")
        safe_print("[INFO] Main Bot + Discord Bot + YamatoPay Bot")
        safe_print("[INFO] Console interaction disabled - bots will not hang")
        safe_print("[INFO] Press Ctrl+C to stop all bots")
        safe_print("==========================================")
        safe_print("")
        
        # Start subprocess with UTF-8 encoding
        env = os.environ.copy()
        env['PYTHONIOENCODING'] = 'utf-8'
        
        process = subprocess.Popen(
            [sys.executable, "main.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            encoding='utf-8',
            errors='replace',
            bufsize=1,
            env=env
        )
        
        # Читаємо вивід в реальному часі
        try:
            while True:
                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    break
                if output:
                    print(output.strip())
                    
        except KeyboardInterrupt:
            print("\\n[WARNING] Stopping bots...")
            process.terminate()
            process.wait()
            
    except Exception as e:
        print(f"[ERROR] Error starting bots: {e}")
    
    print("\\n[OK] Launcher finished")

if __name__ == "__main__":
    main()