"""
Заміна всіх [TAG] на смайлики в Telegram повідомленнях
"""
import os
import re
from pathlib import Path

# Мапа замін
EMOJI_MAP = {
    "[INFO]": "ℹ️",
    "[STATS]": "📈",
    "[USER]": "👤",
    "[OK]": "✅",
    "[SYNC]": "🔄",
    "[START]": "🚀",
    "[DATABASE]": "💾",
    "[PAYMENT]": "💳",
    "[ERROR]": "❌",
    "[WARNING]": "⚠️",
    "[SCHEDULE]": "⏰",
    "[MONEY]": "💰",
    "[CONFIG]": "⚙️",
    "[TARGET]": "🎯",
}

def is_telegram_message_line(line: str) -> bool:
    """Перевіряє, чи це рядок з Telegram повідомленням"""
    telegram_indicators = [
        'await message.answer(',
        'await callback.message.answer(',
        'await message.edit_text(',
        'await callback.message.edit_text(',
        'await bot.send_message(',
        'text=',
        'f"',
        '("',
    ]
    return any(indicator in line for indicator in telegram_indicators)

def should_process_file(filepath: Path) -> bool:
    """Перевіряє, чи потрібно обробляти файл"""
    # Тільки Python файли
    if filepath.suffix != '.py':
        return False
    
    # Пропускаємо цей скрипт, міграції, тести
    skip_files = [
        'replace_tags_with_emoji.py',
        'migrate_',
        'check_',
        'test_',
        'translate_admin.py',
        'fix_encoding.py'
    ]
    
    if any(skip in filepath.name for skip in skip_files):
        return False
    
    # Обробляємо тільки файли з handlers, requests, admin_panel, listener
    process_patterns = [
        'handler',
        'requests.py',
        'admin_panel.py',
        'listener.py',
        'keyboards.py'
    ]
    
    return any(pattern in filepath.name for pattern in process_patterns)

def replace_tags_in_line(line: str) -> tuple[str, bool]:
    """Замінює теги на смайлики в рядку. Повертає (новий_рядок, чи_було_змін)"""
    original = line
    
    # Замінюємо тільки якщо це схоже на Telegram повідомлення
    if is_telegram_message_line(line):
        for tag, emoji in EMOJI_MAP.items():
            # Замінюємо тег на смайлик з пробілом
            line = line.replace(tag, f"{emoji}")
    
    return line, line != original

def process_file(filepath: Path) -> int:
    """Обробляє один файл. Повертає кількість замін"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        new_lines = []
        changes_count = 0
        
        for line in lines:
            new_line, changed = replace_tags_in_line(line)
            new_lines.append(new_line)
            if changed:
                changes_count += 1
        
        if changes_count > 0:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.writelines(new_lines)
            print(f"✅ {filepath.relative_to(Path.cwd())}: {changes_count} замін")
        
        return changes_count
        
    except Exception as e:
        print(f"❌ Помилка в {filepath}: {e}")
        return 0

def main():
    print("=" * 60)
    print("ЗАМІНА ТЕГІВ НА СМАЙЛИКИ В TELEGRAM ПОВІДОМЛЕННЯХ")
    print("=" * 60)
    print()
    
    root_dir = Path.cwd()
    total_files = 0
    total_changes = 0
    
    # Шукаємо всі Python файли
    for filepath in root_dir.rglob('*.py'):
        if should_process_file(filepath):
            changes = process_file(filepath)
            if changes > 0:
                total_files += 1
                total_changes += changes
    
    print()
    print("=" * 60)
    print(f"✅ ЗАВЕРШЕНО")
    print(f"📁 Оброблено файлів: {total_files}")
    print(f"🔄 Всього замін: {total_changes}")
    print("=" * 60)

if __name__ == "__main__":
    main()
