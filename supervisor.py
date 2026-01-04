import subprocess
import sys
import time
import json
import os
import psutil
from datetime import datetime, timezone
import threading

# Colorama for colored console output
from colorama import Fore, Back, Style, init
init(autoreset=True)  # Automatically reset colors after each print


def get_process_stats(proc):
    """Get memory and CPU usage for a process"""
    try:
        if proc.poll() is None:  # Process is running
            p = psutil.Process(proc.pid)
            memory_mb = p.memory_info().rss / 1024 / 1024  # Convert to MB
            cpu_percent = p.cpu_percent(interval=0.1)  # Quick sample
            return f"💾 {memory_mb:.1f}MB 🔥 {cpu_percent:.1f}%"
        else:
            return "[ERROR] Not running"
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
        return "[ERROR] No access"

def format_time_remaining(seconds):
    """Format remaining time in a readable format"""
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def display_status_line(start_time, main_status, pay_status):
    """Display a single line status with timer"""
    elapsed = int(time.time() - start_time)
    remaining = max(0, RESTART_INTERVAL_SECONDS - elapsed)
    
    # Create status indicators
    main_indicator = f"{Fore.GREEN}●{Style.RESET_ALL}" if main_status == "running" else f"{Fore.RED}●{Style.RESET_ALL}"
    pay_indicator = f"{Fore.GREEN}●{Style.RESET_ALL}" if pay_status == "running" else f"{Fore.RED}●{Style.RESET_ALL}"
    
    # Create the status line with proper clearing
    status_line = (
        f"\r{' ' * 100}\r"  # Clear the line first
        f"{Fore.CYAN}┌─ Status: {main_indicator} MAIN {pay_indicator} PAY "
        f"│ ⏱️  Restart in: {Fore.YELLOW}{format_time_remaining(remaining)}{Style.RESET_ALL} "
        f"│ [SYNC] Uptime: {Fore.GREEN}{format_time_remaining(elapsed)}{Fore.CYAN} ─┐{Style.RESET_ALL}"
    )
    
    print(status_line, end='\n', flush=True)  # Use newline instead of carriage return


# Paths to bot entry points
REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
MAIN_PY = os.path.join(REPO_ROOT, 'main.py')
YAMATOPAY_BOT = os.path.join(REPO_ROOT, 'yamatopay', 'bot.py')

# Status file
STATUS_FILE = os.path.join(REPO_ROOT, 'status.json')
LOG_FILE = os.path.join(REPO_ROOT, 'status.log')
MAIN_LOG = os.path.join(REPO_ROOT, 'main.log')
PAY_LOG = os.path.join(REPO_ROOT, 'yamatopay.log')

RESTART_INTERVAL_SECONDS = 6 * 60 * 60  # 6 hours


def write_status(status_data):
    status_data['timestamp'] = datetime.now(timezone.utc).isoformat()
    try:
        with open(STATUS_FILE, 'w', encoding='utf-8') as f:
            json.dump(status_data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Failed to write status: {e}")

    # Append concise status line to text log
    try:
        with open(LOG_FILE, 'a', encoding='utf-8') as lf:
            lf.write(f"[{status_data['timestamp']}] {status_data}\n")
    except Exception:
        pass


def start_process(cmd, name):
    env = os.environ.copy()
    # Force UTF-8 for child process stdio to avoid Windows charmaps issues
    env['PYTHONIOENCODING'] = env.get('PYTHONIOENCODING', 'utf-8')
    return subprocess.Popen(
        [sys.executable, cmd],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=REPO_ROOT,
        text=True,
        encoding='utf-8',
        errors='replace',
        bufsize=1,
        env=env
    )

# Try to set our own stdio to UTF-8 as well
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass


def collect_output(proc):
    out = []
    err = []
    try:
        if proc.stdout:
            out = proc.stdout.readlines()[-10:]
        if proc.stderr:
            err = proc.stderr.readlines()[-10:]
    except Exception:
        pass
    return ''.join(out), ''.join(err)


def terminate_process(proc):
    """Gracefully terminate process with proper cleanup"""
    if proc and proc.poll() is None:
        try:
            print(f"{Fore.YELLOW}[SYNC] Gracefully terminating process (PID: {proc.pid})...{Style.RESET_ALL}")
            proc.terminate()
            try:
                # Give process more time to clean up (especially Discord connections)
                proc.wait(timeout=30)  # Increased from 20 to 30 seconds
                print(f"{Fore.GREEN}[OK] Process terminated gracefully{Style.RESET_ALL}")
            except subprocess.TimeoutExpired:
                print(f"{Fore.RED}[WARNING] Process didn't terminate gracefully, forcing kill...{Style.RESET_ALL}")
                proc.kill()
                try:
                    proc.wait(timeout=10)
                    print(f"{Fore.YELLOW}💀 Process killed forcefully{Style.RESET_ALL}")
                except subprocess.TimeoutExpired:
                    print(f"{Fore.RED}💥 Failed to kill process completely{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}[ERROR] Error terminating process: {e}{Style.RESET_ALL}")
            try:
                proc.kill()
            except Exception:
                pass


def run_supervisor():
    print(f"{Fore.MAGENTA}{Style.BRIGHT}[START] SUPERVISOR STARTING{Style.RESET_ALL}")
    print(f"{Fore.WHITE}Managing: {Fore.CYAN}main.py{Style.RESET_ALL} & {Fore.GREEN}yamatopay/bot.py{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}⏰ Auto-restart every: {Fore.WHITE}{RESTART_INTERVAL_SECONDS // 3600} hours{Style.RESET_ALL}")
    print(f"{Fore.WHITE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Style.RESET_ALL}")
    print()  # Add spacing
    while True:
        # Start both processes
        main_proc = start_process(MAIN_PY, 'main.py')
        pay_proc = start_process(YAMATOPAY_BOT, 'yamatopay/bot.py')
        
        # Verify both processes started successfully
        time.sleep(5)  # Give processes time to initialize
        
        if main_proc.poll() is not None:
            print(f"{Fore.RED}[ERROR] Main bot failed to start! Exit code: {main_proc.poll()}{Style.RESET_ALL}")
        else:
            print(f"{Fore.GREEN}[OK] Main bot started successfully{Style.RESET_ALL}")
            
        if pay_proc.poll() is not None:
            print(f"{Fore.RED}[ERROR] Payment bot failed to start! Exit code: {pay_proc.poll()}{Style.RESET_ALL}")
        else:
            print(f"{Fore.GREEN}[OK] Payment bot started successfully{Style.RESET_ALL}")

        # Stream child outputs into status.log with prefixes
        def stream(pipe, prefix, bot_log_path, color_tag):
            try:
                with open(LOG_FILE, 'a', encoding='utf-8') as lf:
                    botlf = open(bot_log_path, 'a', encoding='utf-8')
                    for line in pipe:
                        ts = datetime.now(timezone.utc).isoformat()
                        lf.write(f"[{ts}] {prefix} | {line}")
                        botlf.write(f"[{ts}] {line}")
                        # Also echo to console with color and formatting
                        try:
                            # Clean the line and add proper formatting
                            clean_line = line.rstrip()
                            if clean_line:
                                # Skip repetitive scheduler logs to reduce noise
                                skip_patterns = [
                                    "Running job \"UserNotification",
                                    "Running job \"UserExpirationScheduler",
                                    "Job \"UserNotification",
                                    "Job \"UserExpirationScheduler",
                                    "Notification done, count = 0",
                                    "delete ids from db and groups: []",
                                    "Проверка завершена",
                                    "Redis connection check: OK"
                                ]
                                
                                if any(pattern in clean_line for pattern in skip_patterns):
                                    return  # Skip noisy logs
                                
                                # Add timestamp for better readability
                                timestamp = datetime.now().strftime('%H:%M:%S')
                                
                                # Detect log levels and apply additional coloring
                                if any(level in clean_line for level in ['ERROR', 'CRITICAL']):
                                    formatted_line = f"{color_tag} {Fore.RED}🚨 {clean_line}{Style.RESET_ALL}"
                                elif 'WARNING' in clean_line:
                                    formatted_line = f"{color_tag} {Fore.YELLOW}[WARNING]  {clean_line}{Style.RESET_ALL}"
                                elif any(success in clean_line for success in ['[OK]', 'SUCCESS']):
                                    formatted_line = f"{color_tag} {Fore.GREEN}[OK] {clean_line}{Style.RESET_ALL}"
                                elif 'INFO' in clean_line and any(emoji in clean_line for emoji in ['[START]', '[PAYMENT]', '[SYNC]', '[OK]', '[STATS]', '🔵', '[INFO]']):
                                    formatted_line = f"{color_tag} {Fore.WHITE}{clean_line}{Style.RESET_ALL}"
                                elif 'DEBUG' in clean_line:
                                    formatted_line = f"{color_tag} {Fore.LIGHTBLACK_EX}🔍 {clean_line}{Style.RESET_ALL}"
                                elif 'Scheduler started' in clean_line or 'Bot is ready' in clean_line:
                                    formatted_line = f"{color_tag} {Fore.GREEN}[TARGET] {clean_line}{Style.RESET_ALL}"
                                elif 'Start polling' in clean_line or 'Run polling' in clean_line:
                                    formatted_line = f"{color_tag} {Fore.MAGENTA}[SYNC] {clean_line}{Style.RESET_ALL}"
                                elif 'Logged in as' in clean_line:
                                    formatted_line = f"{color_tag} {Fore.CYAN}[USER] {clean_line}{Style.RESET_ALL}"
                                else:
                                    formatted_line = f"{color_tag} {clean_line}"
                                print(formatted_line)
                        except Exception:
                            # If console can't render, skip
                            pass
                botlf.close()
            except Exception:
                pass

        # Colorful tags for console
        MAIN_TAG_OUT = f'{Fore.CYAN}{Style.BRIGHT}[🔵 YAMATO MAIN]{Style.RESET_ALL}'
        MAIN_TAG_ERR = f'{Fore.YELLOW}{Style.BRIGHT}[[WARNING]  YAMATO MAIN]{Style.RESET_ALL}'
        PAY_TAG_OUT =  f'{Fore.GREEN}{Style.BRIGHT}[[PAYMENT] YAMATO PAY ]{Style.RESET_ALL}'
        PAY_TAG_ERR =  f'{Fore.RED}{Style.BRIGHT}[[ERROR] YAMATO PAY ]{Style.RESET_ALL}'

        t1 = threading.Thread(target=stream, args=(main_proc.stdout, 'main.py stdout', MAIN_LOG, MAIN_TAG_OUT), daemon=True)
        t2 = threading.Thread(target=stream, args=(main_proc.stderr, 'main.py stderr', MAIN_LOG, MAIN_TAG_ERR), daemon=True)
        t3 = threading.Thread(target=stream, args=(pay_proc.stdout, 'yamatopay/bot.py stdout', PAY_LOG, PAY_TAG_OUT), daemon=True)
        t4 = threading.Thread(target=stream, args=(pay_proc.stderr, 'yamatopay/bot.py stderr', PAY_LOG, PAY_TAG_ERR), daemon=True)
        t1.start(); t2.start(); t3.start(); t4.start()

        start_time = time.time()

        write_status({
            'main.py': {'status': 'running'},
            'yamatopay/bot.py': {'status': 'running'}
        })
        
        print(f"{Fore.GREEN}[OK] Both bots started successfully{Style.RESET_ALL}")
        print(f"{Fore.CYAN}[STATS] Monitoring processes...{Style.RESET_ALL}")
        print()  # Space before status line

        # Monitor loop until restart interval or a process exits
        last_status_update = 0
        status_counter = 0
        while True:
            current_time = time.time()
            
            # Update status display every 10 seconds
            if current_time - last_status_update >= 10:
                main_code = main_proc.poll()
                pay_code = pay_proc.poll()
                
                main_status = 'running' if main_code is None else 'exited'
                pay_status = 'running' if pay_code is None else 'exited'
                
                # Add separator line every 5 status updates for clarity
                status_counter += 1
                if status_counter % 5 == 0:
                    print(f"{Fore.LIGHTBLACK_EX}├{'─' * 70}┤{Style.RESET_ALL}")
                
                display_status_line(start_time, main_status, pay_status)
                
                # Show resource usage every 20 updates (every 200 seconds = ~3.3 minutes)
                if status_counter % 20 == 0:
                    main_stats = get_process_stats(main_proc)
                    pay_stats = get_process_stats(pay_proc)
                    print(f"{Fore.CYAN}[STATS] Resource usage:{Style.RESET_ALL}")
                    print(f"{Fore.CYAN}   • Main bot:    {main_stats}{Style.RESET_ALL}")
                    print(f"{Fore.CYAN}   • Payment bot: {pay_stats}{Style.RESET_ALL}")
                    
                    # Check for memory leaks (>500MB is suspicious for Telegram bots)
                    try:
                        if main_proc.poll() is None:
                            main_mem = psutil.Process(main_proc.pid).memory_info().rss / 1024 / 1024
                            if main_mem > 500:
                                print(f"{Fore.YELLOW}[WARNING]  Main bot using high memory: {main_mem:.1f}MB{Style.RESET_ALL}")
                        
                        if pay_proc.poll() is None:
                            pay_mem = psutil.Process(pay_proc.pid).memory_info().rss / 1024 / 1024
                            if pay_mem > 500:
                                print(f"{Fore.YELLOW}[WARNING]  Payment bot using high memory: {pay_mem:.1f}MB{Style.RESET_ALL}")
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                
                # Check if Discord bot is responding (look for Discord messages in logs)
                if status_counter % 30 == 0:  # Every 5 minutes
                    print(f"{Fore.BLUE}🔍 Checking Discord bot status...{Style.RESET_ALL}")
                last_status_update = current_time

                status = {
                    'main.py': {
                        'status': main_status,
                        'returncode': main_code,
                        'uptime_seconds': int(current_time - start_time)
                    },
                    'yamatopay/bot.py': {
                        'status': pay_status,
                        'returncode': pay_code,
                        'uptime_seconds': int(current_time - start_time)
                    }
                }
                write_status(status)

                # If any process exited early, capture output and restart both
                if (main_code is not None) or (pay_code is not None):
                    print()  # New line after status
                    print(f"{Fore.RED}{'=' * 60}{Style.RESET_ALL}")
                    print(f"{Fore.RED}🚨 PROCESS EXIT DETECTED{Style.RESET_ALL}")
                    print(f"{Fore.RED}{'=' * 60}{Style.RESET_ALL}")
                    out_main, err_main = collect_output(main_proc)
                    out_pay, err_pay = collect_output(pay_proc)
                    # Print concise exit info to console
                    if main_code is not None:
                        lines = [l for l in err_main.strip().splitlines() if l.strip()]
                        first_err = lines[-1] if lines else '(no stderr)'
                        print(f"{Fore.RED}💥 main.py exited with code {main_code}{Style.RESET_ALL} | {Fore.YELLOW}{first_err}{Style.RESET_ALL}")
                        
                        # Log additional error context if available
                        if err_main.strip():
                            print(f"{Fore.YELLOW}📋 Main bot stderr (last 8 lines):{Style.RESET_ALL}")
                            stderr_lines = err_main.strip().split('\n')
                            for line in stderr_lines[-8:]:  # Show last 8 lines
                                if line.strip():  # Skip empty lines
                                    print(f"{Fore.LIGHTBLACK_EX}   {line.strip()}{Style.RESET_ALL}")
                        
                        if out_main.strip():
                            print(f"{Fore.CYAN}📋 Main bot stdout (last 5 lines):{Style.RESET_ALL}")
                            stdout_lines = out_main.strip().split('\n')
                            for line in stdout_lines[-5:]:  # Show last 5 lines
                                if line.strip():  # Skip empty lines
                                    print(f"{Fore.LIGHTBLACK_EX}   {line.strip()}{Style.RESET_ALL}")
                    
                    if pay_code is not None:
                        lines = [l for l in err_pay.strip().splitlines() if l.strip()]
                        first_err = lines[-1] if lines else '(no stderr)'
                        print(f"{Fore.RED}💥 yamatopay/bot.py exited with code {pay_code}{Style.RESET_ALL} | {Fore.YELLOW}{first_err}{Style.RESET_ALL}")
                        
                        # Log additional error context if available  
                        if err_pay.strip():
                            print(f"{Fore.YELLOW}📋 Payment bot stderr (last 8 lines):{Style.RESET_ALL}")
                            stderr_lines = err_pay.strip().split('\n')
                            for line in stderr_lines[-8:]:  # Show last 8 lines
                                if line.strip():  # Skip empty lines
                                    print(f"{Fore.LIGHTBLACK_EX}   {line.strip()}{Style.RESET_ALL}")
                        
                        if out_pay.strip():
                            print(f"{Fore.CYAN}📋 Payment bot stdout (last 5 lines):{Style.RESET_ALL}")
                            stdout_lines = out_pay.strip().split('\n')
                            for line in stdout_lines[-5:]:  # Show last 5 lines
                                if line.strip():  # Skip empty lines
                                    print(f"{Fore.LIGHTBLACK_EX}   {line.strip()}{Style.RESET_ALL}")
                    write_status({
                        'main.py': {
                            'status': 'exited',
                            'returncode': main_code,
                            'last_stdout_tail': out_main,
                            'last_stderr_tail': err_main
                        },
                        'yamatopay/bot.py': {
                            'status': 'exited',
                            'returncode': pay_code,
                            'last_stdout_tail': out_pay,
                            'last_stderr_tail': err_pay
                        }
                    })
                    break

            # Timed restart check
            if current_time - start_time >= RESTART_INTERVAL_SECONDS:
                print()  # New line after status
                print(f"{Fore.GREEN}{'=' * 60}{Style.RESET_ALL}")
                print(f"{Fore.GREEN}⏰ SCHEDULED RESTART TIME REACHED{Style.RESET_ALL}")
                print(f"{Fore.GREEN}{'=' * 60}{Style.RESET_ALL}")
                print(f"{Fore.CYAN}[STATS] Current process status before restart:{Style.RESET_ALL}")
                print(f"{Fore.CYAN}   • main.py: {'running' if main_proc.poll() is None else 'exited'}{Style.RESET_ALL}")
                print(f"{Fore.CYAN}   • yamatopay/bot.py: {'running' if pay_proc.poll() is None else 'exited'}{Style.RESET_ALL}")
                print(f"{Fore.CYAN}   • Total uptime: {format_time_remaining(int(current_time - start_time))}{Style.RESET_ALL}")
                write_status({
                    'main.py': {'status': 'restarting'},
                    'yamatopay/bot.py': {'status': 'restarting'}
                })
                break
            
            time.sleep(2)  # Check every 2 seconds for responsive updates

        # Terminate both and loop to restart
        print(f"{Fore.YELLOW}[SYNC] Initiating graceful shutdown...{Style.RESET_ALL}")
        
        # Terminate main bot first (usually faster to shut down)
        terminate_process(main_proc)
        
        # Give a moment between shutdowns
        time.sleep(2)
        
        # Then terminate payment bot (may have more complex cleanup)
        terminate_process(pay_proc)

        print(f"{Fore.YELLOW}{Style.BRIGHT}[SYNC] Restarting both bots...{Style.RESET_ALL}")
        print(f"{Fore.WHITE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Style.RESET_ALL}")
        
        # Give extra time for Discord connections to fully close and system to clean up
        print(f"{Fore.CYAN}⏳ Waiting for system cleanup (Discord connections, etc.)...{Style.RESET_ALL}")
        time.sleep(8)  # Increased from 3 to 8 seconds for Discord cleanup


if __name__ == '__main__':
    try:
        run_supervisor()
    except KeyboardInterrupt:
        print(f"{Fore.RED}{Style.BRIGHT}🛑 Supervisor stopped by user{Style.RESET_ALL}")
    except Exception as e:
        write_status({'supervisor_error': str(e)})
        raise
