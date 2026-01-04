"""
🔧 СТВОРЕННЯ SQL ТРИГЕРІВ ДЛЯ АВТОМАТИЧНОЇ СИНХРОНІЗАЦІЇ
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Встановлює тригери які автоматично синхронізують таблиці
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import sqlite3
from pathlib import Path

def setup_triggers():
    """Встановлює SQL тригери для автоматичної синхронізації"""
    db_path = Path("db.sqlite3")
    
    if not db_path.exists():
        print("❌ База даних не знайдена")
        return
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    print("=" * 60)
    print("🔧 ВСТАНОВЛЕННЯ SQL ТРИГЕРІВ")
    print("=" * 60)
    
    # Тригер 1: Автоматично створювати User при створенні UserPayed
    trigger_1 = """
    CREATE TRIGGER IF NOT EXISTS auto_create_user_on_userpayed_insert
    AFTER INSERT ON userpayed
    FOR EACH ROW
    WHEN NOT EXISTS (SELECT 1 FROM users WHERE tg_id = NEW.tg_id)
    BEGIN
        INSERT INTO users (tg_id, user_name, date_reg)
        VALUES (NEW.tg_id, 'Unknown', NEW.date_start);
    END;
    """
    
    try:
        cursor.execute(trigger_1)
        print("✅ Тригер 1: auto_create_user_on_userpayed_insert")
        print("   Автоматично створює User при створенні UserPayed")
    except Exception as e:
        print(f"❌ Помилка створення тригера 1: {e}")
    
    # Тригер 2: Автоматично оновлювати date_reg в User при оновленні UserPayed
    trigger_2 = """
    CREATE TRIGGER IF NOT EXISTS auto_update_user_on_userpayed_update
    AFTER UPDATE ON userpayed
    FOR EACH ROW
    WHEN NOT EXISTS (SELECT 1 FROM users WHERE tg_id = NEW.tg_id)
    BEGIN
        INSERT INTO users (tg_id, user_name, date_reg)
        VALUES (NEW.tg_id, 'Unknown', NEW.date_start);
    END;
    """
    
    try:
        cursor.execute(trigger_2)
        print("✅ Тригер 2: auto_update_user_on_userpayed_update")
        print("   Автоматично створює User при оновленні UserPayed")
    except Exception as e:
        print(f"❌ Помилка створення тригера 2: {e}")
    
    # Тригер 3: Автоматично створювати User при створенні UserOrder
    trigger_3 = """
    CREATE TRIGGER IF NOT EXISTS auto_create_user_on_userorder_insert
    AFTER INSERT ON userorder
    FOR EACH ROW
    WHEN NOT EXISTS (SELECT 1 FROM users WHERE tg_id = NEW.tg_id)
    BEGIN
        INSERT INTO users (tg_id, user_name, date_reg)
        VALUES (NEW.tg_id, COALESCE(NEW.name, 'Unknown'), NEW.date_reg);
    END;
    """
    
    try:
        cursor.execute(trigger_3)
        print("✅ Тригер 3: auto_create_user_on_userorder_insert")
        print("   Автоматично створює User при створенні UserOrder")
    except Exception as e:
        print(f"❌ Помилка створення тригера 3: {e}")
    
    conn.commit()
    
    # Перевірка встановлених тригерів
    print("\n" + "=" * 60)
    print("📋 ВСТАНОВЛЕНІ ТРИГЕРИ:")
    print("=" * 60)
    
    cursor.execute("""
        SELECT name, sql FROM sqlite_master 
        WHERE type='trigger' 
        ORDER BY name
    """)
    
    triggers = cursor.fetchall()
    if triggers:
        for i, (name, sql) in enumerate(triggers, 1):
            print(f"\n{i}. {name}")
    else:
        print("⚠️ Тригери не знайдені")
    
    conn.close()
    
    print("\n" + "=" * 60)
    print("✅ ВСТАНОВЛЕННЯ ЗАВЕРШЕНО")
    print("=" * 60)

if __name__ == "__main__":
    setup_triggers()
