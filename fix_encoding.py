#!/usr/bin/env python3
"""
Замінює всі емодзі в Python файлах на ASCII текст
для сумісності з Windows консоллю (cp1251)
"""

import os
import re

# Мапінг емодзі -> ASCII текст
EMOJI_MAP = {
    '✅': '✅',
    '❌': '❌',
    '⚠️': '⚠️',
    '🔄': '🔄',
    '🚀': '🚀',
    '📈': '📈',
    '💳': '💳',
    '👤': '👤',
    '🎯': '🎯',
    '💰': '💰',
    '⏰': '⏰',
    '[SECURITY]': '[SECURITY]',
    '💾': '💾',
    '[CLEANUP]': '[CLEANUP]',
    'ℹ️': 'ℹ️',
}

def replace_emoji_in_file(filepath):
    """Замінює емодзі в файлі"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # Замінюємо всі емодзі
        for emoji, text in EMOJI_MAP.items():
            content = content.replace(emoji, text)
        
        # Якщо були зміни - записуємо
        if content != original_content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"✅ Fixed: {filepath}")
            return True
        return False
    except Exception as e:
        print(f"❌ {filepath}: {e}")
        return False

def main():
    """Проходить по всіх Python файлах і замінює емодзі"""
    fixed_count = 0
    
    for root, dirs, files in os.walk('.'):
        # Пропускаємо __pycache__, venv, .git
        dirs[:] = [d for d in dirs if d not in ['__pycache__', 'venv', '.git', 'node_modules']]
        
        for file in files:
            if file.endswith('.py'):
                filepath = os.path.join(root, file)
                if replace_emoji_in_file(filepath):
                    fixed_count += 1
    
    print(f"\n✅ Fixed {fixed_count} files")

if __name__ == '__main__':
    main()
