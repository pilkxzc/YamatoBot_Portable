from sqlalchemy import BigInteger, String, ForeignKey, DateTime, Text, Integer
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine
import os
import sqlite3
from pathlib import Path

# ════════════════════════════════════════════════════════════════
# [DATABASE] SHARED DATABASE PATH
# ════════════════════════════════════════════════════════════════
# Шлях до спільної БД - ДВА рівні вгору від цього файлу
# yamatopay/database/models.py -> yamatopay/ -> yamato_voronka/ -> db.sqlite3

# Поточний файл: yamatopay/database/models.py
current_dir = os.path.dirname(__file__)  # yamatopay/database/
yamatopay_dir = os.path.dirname(current_dir)  # yamatopay/
project_root = os.path.dirname(yamatopay_dir)  # yamato_voronka/
DB_PATH = os.path.join(project_root, "db.sqlite3")

print(f"[DATABASE]  Database path: {DB_PATH}")
print(f"[OK] Exists: {os.path.exists(DB_PATH)}")

engine = create_async_engine(url=f"sqlite+aiosqlite:///{DB_PATH}")
async_session = async_sessionmaker(engine)


def setup_triggers():
    """Встановлює SQL тригери для автоматичної синхронізації при старті"""
    db_path = Path(DB_PATH)
    if not db_path.exists():
        return
    
    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # Тригер: автоматично створювати User при створенні UserPayed
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS auto_create_user_on_userpayed_insert
            AFTER INSERT ON userpayed
            FOR EACH ROW
            WHEN NOT EXISTS (SELECT 1 FROM users WHERE tg_id = NEW.tg_id)
            BEGIN
                INSERT INTO users (tg_id, user_name, date_reg)
                VALUES (NEW.tg_id, 'Unknown', NEW.date_start);
            END;
        """)
        
        # Тригер: автоматично створювати User при оновленні UserPayed
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS auto_update_user_on_userpayed_update
            AFTER UPDATE ON userpayed
            FOR EACH ROW
            WHEN NOT EXISTS (SELECT 1 FROM users WHERE tg_id = NEW.tg_id)
            BEGIN
                INSERT INTO users (tg_id, user_name, date_reg)
                VALUES (NEW.tg_id, 'Unknown', NEW.date_start);
            END;
        """)
        
        # Тригер: автоматично створювати User при створенні UserOrder
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS auto_create_user_on_userorder_insert
            AFTER INSERT ON userorder
            FOR EACH ROW
            WHEN NOT EXISTS (SELECT 1 FROM users WHERE tg_id = NEW.tg_id)
            BEGIN
                INSERT INTO users (tg_id, user_name, date_reg)
                VALUES (NEW.tg_id, COALESCE(NEW.name, 'Unknown'), NEW.date_reg);
            END;
        """)
        
        conn.commit()
        conn.close()
        print("✅ SQL тригери встановлено (YamatoPay)")
    except Exception as e:
        print(f"⚠️ Помилка встановлення тригерів: {e}")


class Base(AsyncAttrs, DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id = mapped_column(BigInteger)
    user_name: Mapped[str] = mapped_column(String(25))
    date_reg = mapped_column(DateTime)
    

class UserOrder(Base):
    __tablename__ = "userorder"
    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id = mapped_column(BigInteger)
    date_reg: Mapped[DateTime] = mapped_column(DateTime)
    date_exp: Mapped[DateTime] = mapped_column(DateTime)
    price_plan: Mapped[float] = mapped_column()
    day_plan: Mapped[int] = mapped_column()
    name: Mapped[str] = mapped_column(String(20))
    email: Mapped[str] = mapped_column(String(20))



class UserPayed(Base):
    __tablename__ = "userpayed"
    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id = mapped_column(BigInteger)
    date_start: Mapped[DateTime] = mapped_column(DateTime)
    date_exp: Mapped[DateTime] = mapped_column(DateTime)
    price_plan: Mapped[float] = mapped_column()
    tg_link: Mapped[str] = mapped_column(String(50))
    disc_link: Mapped[str] = mapped_column(String(50))
    date_notif1: Mapped[DateTime] = mapped_column(DateTime)
    date_notif2: Mapped[DateTime] = mapped_column(DateTime)
    date_notif3: Mapped[DateTime] = mapped_column(DateTime)

class Influencer(Base):
    __tablename__ = "influencer"
    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id = mapped_column(BigInteger)
    promo: Mapped[str] = mapped_column(String(20))

class InfluencersID(Base):
    __tablename__ = "influencersid"
    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id = mapped_column(BigInteger)
    promo_code: Mapped[str] = mapped_column(String(20))


class FunnelProgress(Base):
    """Збереження прогресу воронки Yamato"""
    __tablename__ = "funnel_progress"
    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id = mapped_column(BigInteger, unique=True, index=True)
    stage: Mapped[str] = mapped_column(String(50))  # start, tutorial_sent, survey_started, completed
    data: Mapped[str] = mapped_column(Text)  # JSON з усіма даними користувача
    last_updated: Mapped[DateTime] = mapped_column(DateTime)


class ScheduledBlock(Base):
    """Заплановані блоки воронки для відправки"""
    __tablename__ = "scheduled_blocks"
    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id = mapped_column(BigInteger, index=True)
    block_key: Mapped[str] = mapped_column(String(20))  # block2, block3, block4, etc
    scheduled_time: Mapped[DateTime] = mapped_column(DateTime, index=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime)
    sent: Mapped[int] = mapped_column(Integer, default=0)  # 0 - pending, 1 - sent, 2 - cancelled


async def async_main():
    """Ініціалізація бази даних"""
    # Спочатку створюємо таблиці
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Потім встановлюємо тригери (синхронно, бо SQLite)
    setup_triggers()
