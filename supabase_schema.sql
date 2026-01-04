-- ════════════════════════════════════════════════════════════════
-- 🗄️ YAMATO BOT - SUPABASE DATABASE SCHEMA
-- ════════════════════════════════════════════════════════════════
-- Повна схема бази даних для Yamato Bot Ecosystem
-- Скопіюйте весь код та виконайте в Supabase SQL Editor
-- ════════════════════════════════════════════════════════════════

-- 🧹 ОЧИСТКА (якщо потрібно перестворити таблиці)
-- DROP TABLE IF EXISTS analytics_events CASCADE;
-- DROP TABLE IF EXISTS payments CASCADE;
-- DROP TABLE IF EXISTS scheduled_blocks CASCADE;
-- DROP TABLE IF EXISTS funnel_progress CASCADE;
-- DROP TABLE IF EXISTS subscriptions CASCADE;
-- DROP TABLE IF EXISTS influencers_id CASCADE;
-- DROP TABLE IF EXISTS influencers CASCADE;
-- DROP TABLE IF EXISTS user_orders CASCADE;
-- DROP TABLE IF EXISTS users CASCADE;

-- ════════════════════════════════════════════════════════════════
-- 👤 USERS TABLE
-- ════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    tg_id BIGINT UNIQUE NOT NULL,
    user_name VARCHAR(255),
    email VARCHAR(255),
    name VARCHAR(255),
    date_reg TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Індекси
CREATE INDEX IF NOT EXISTS idx_users_tg_id ON users(tg_id);
CREATE INDEX IF NOT EXISTS idx_users_user_name ON users(user_name);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

-- Коментарі
COMMENT ON TABLE users IS 'Основна таблиця користувачів Telegram';
COMMENT ON COLUMN users.tg_id IS 'Telegram User ID';
COMMENT ON COLUMN users.user_name IS 'Telegram username (@username)';
COMMENT ON COLUMN users.email IS 'Email адреса користувача';
COMMENT ON COLUMN users.name IS 'Ім''я користувача';
COMMENT ON COLUMN users.date_reg IS 'Дата реєстрації';

-- ════════════════════════════════════════════════════════════════
-- 📝 USER_ORDERS TABLE (Замовлення користувачів)
-- ════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS user_orders (
    id BIGSERIAL PRIMARY KEY,
    tg_id BIGINT NOT NULL REFERENCES users(tg_id) ON DELETE CASCADE,
    date_reg TIMESTAMPTZ DEFAULT NOW(),
    date_exp TIMESTAMPTZ,
    price_plan DECIMAL(10, 2),
    day_plan INTEGER,
    name VARCHAR(255),
    email VARCHAR(255),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Індекси
CREATE INDEX IF NOT EXISTS idx_user_orders_tg_id ON user_orders(tg_id);
CREATE INDEX IF NOT EXISTS idx_user_orders_date_exp ON user_orders(date_exp);

-- Коментарі
COMMENT ON TABLE user_orders IS 'Замовлення користувачів (очікують оплати)';
COMMENT ON COLUMN user_orders.price_plan IS 'Ціна обраного плану';
COMMENT ON COLUMN user_orders.day_plan IS 'Кількість днів підписки';
COMMENT ON COLUMN user_orders.date_exp IS 'Очікувана дата закінчення';

-- ════════════════════════════════════════════════════════════════
-- 💳 SUBSCRIPTIONS TABLE (Активні підписки)
-- ════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS subscriptions (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(tg_id) ON DELETE CASCADE,
    plan_type VARCHAR(50) NOT NULL DEFAULT 'standard',
    start_date TIMESTAMPTZ,
    end_date TIMESTAMPTZ,
    price_plan DECIMAL(10, 2),
    tg_link VARCHAR(500),
    disc_link VARCHAR(500),
    date_notif1 TIMESTAMPTZ,
    date_notif2 TIMESTAMPTZ,
    date_notif3 TIMESTAMPTZ,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Індекси
CREATE INDEX IF NOT EXISTS idx_subscriptions_user_id ON subscriptions(user_id);
CREATE INDEX IF NOT EXISTS idx_subscriptions_is_active ON subscriptions(is_active);
CREATE INDEX IF NOT EXISTS idx_subscriptions_end_date ON subscriptions(end_date);
CREATE INDEX IF NOT EXISTS idx_subscriptions_plan_type ON subscriptions(plan_type);

-- Коментарі
COMMENT ON TABLE subscriptions IS 'Активні підписки користувачів';
COMMENT ON COLUMN subscriptions.user_id IS 'Telegram User ID';
COMMENT ON COLUMN subscriptions.plan_type IS 'Тип підписки (standard, premium, vip)';
COMMENT ON COLUMN subscriptions.start_date IS 'Дата початку підписки';
COMMENT ON COLUMN subscriptions.end_date IS 'Дата закінчення підписки';
COMMENT ON COLUMN subscriptions.tg_link IS 'Посилання на Telegram групу';
COMMENT ON COLUMN subscriptions.disc_link IS 'Посилання на Discord сервер';
COMMENT ON COLUMN subscriptions.date_notif1 IS 'Дата першого нагадування (за 7 днів)';
COMMENT ON COLUMN subscriptions.date_notif2 IS 'Дата другого нагадування (за 3 дні)';
COMMENT ON COLUMN subscriptions.date_notif3 IS 'Дата третього нагадування (за 1 день)';

-- ════════════════════════════════════════════════════════════════
-- 🎯 INFLUENCERS TABLE (Інфлюєнсери з промокодами)
-- ════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS influencers (
    id BIGSERIAL PRIMARY KEY,
    tg_id BIGINT UNIQUE NOT NULL REFERENCES users(tg_id) ON DELETE CASCADE,
    promo VARCHAR(50) UNIQUE NOT NULL,
    discount_percent INTEGER DEFAULT 0,
    total_uses INTEGER DEFAULT 0,
    total_revenue DECIMAL(10, 2) DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Індекси
CREATE INDEX IF NOT EXISTS idx_influencers_tg_id ON influencers(tg_id);
CREATE INDEX IF NOT EXISTS idx_influencers_promo ON influencers(promo);
CREATE INDEX IF NOT EXISTS idx_influencers_is_active ON influencers(is_active);

-- Коментарі
COMMENT ON TABLE influencers IS 'Інфлюєнсери та їхні промокоди';
COMMENT ON COLUMN influencers.promo IS 'Унікальний промокод';
COMMENT ON COLUMN influencers.discount_percent IS 'Відсоток знижки (0-100)';
COMMENT ON COLUMN influencers.total_uses IS 'Загальна кількість використань промокоду';
COMMENT ON COLUMN influencers.total_revenue IS 'Загальний дохід від промокоду';

-- ════════════════════════════════════════════════════════════════
-- 👥 INFLUENCERS_ID TABLE (Користувачі що використали промокод)
-- ════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS influencers_id (
    id BIGSERIAL PRIMARY KEY,
    tg_id BIGINT NOT NULL REFERENCES users(tg_id) ON DELETE CASCADE,
    promo_code VARCHAR(50) NOT NULL,
    influencer_id BIGINT REFERENCES influencers(id) ON DELETE SET NULL,
    used_at TIMESTAMPTZ DEFAULT NOW()
);

-- Індекси
CREATE INDEX IF NOT EXISTS idx_influencers_id_tg_id ON influencers_id(tg_id);
CREATE INDEX IF NOT EXISTS idx_influencers_id_promo_code ON influencers_id(promo_code);
CREATE INDEX IF NOT EXISTS idx_influencers_id_influencer_id ON influencers_id(influencer_id);

-- Унікальність: один користувач може використати промокод тільки один раз
CREATE UNIQUE INDEX IF NOT EXISTS idx_influencers_id_unique ON influencers_id(tg_id, promo_code);

-- Коментарі
COMMENT ON TABLE influencers_id IS 'Історія використання промокодів користувачами';
COMMENT ON COLUMN influencers_id.tg_id IS 'Користувач що використав промокод';
COMMENT ON COLUMN influencers_id.promo_code IS 'Використаний промокод';
COMMENT ON COLUMN influencers_id.used_at IS 'Дата та час використання';

-- ════════════════════════════════════════════════════════════════

-- 💳 SUBSCRIPTIONS TABLE
CREATE TABLE IF NOT EXISTS subscriptions (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(tg_id) ON DELETE CASCADE,
    plan_type TEXT NOT NULL DEFAULT 'standard',
    start_date TIMESTAMPTZ,
    end_date TIMESTAMPTZ,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Індекси
CREATE INDEX IF NOT EXISTS idx_subscriptions_user_id ON subscriptions(user_id);
CREATE INDEX IF NOT EXISTS idx_subscriptions_is_active ON subscriptions(is_active);
CREATE INDEX IF NOT EXISTS idx_subscriptions_end_date ON subscriptions(end_date);

-- ════════════════════════════════════════════════════════════════

-- 🔄 FUNNEL PROGRESS TABLE
CREATE TABLE IF NOT EXISTS funnel_progress (
    id BIGSERIAL PRIMARY KEY,
    tg_id BIGINT UNIQUE NOT NULL REFERENCES users(tg_id) ON DELETE CASCADE,
    stage TEXT NOT NULL,
    data JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Індекси
CREATE INDEX IF NOT EXISTS idx_funnel_progress_tg_id ON funnel_progress(tg_id);
CREATE INDEX IF NOT EXISTS idx_funnel_progress_stage ON funnel_progress(stage);

-- ════════════════════════════════════════════════════════════════

-- 📅 SCHEDULED BLOCKS TABLE
CREATE TABLE IF NOT EXISTS scheduled_blocks (
    id BIGSERIAL PRIMARY KEY,
    tg_id BIGINT NOT NULL REFERENCES users(tg_id) ON DELETE CASCADE,
    block_key TEXT NOT NULL,
    scheduled_time TIMESTAMPTZ NOT NULL,
    is_sent BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(tg_id, block_key)
);

-- Індекси
CREATE INDEX IF NOT EXISTS idx_scheduled_blocks_tg_id ON scheduled_blocks(tg_id);
CREATE INDEX IF NOT EXISTS idx_scheduled_blocks_scheduled_time ON scheduled_blocks(scheduled_time);
CREATE INDEX IF NOT EXISTS idx_scheduled_blocks_is_sent ON scheduled_blocks(is_sent);

-- ════════════════════════════════════════════════════════════════

-- 💰 PAYMENTS TABLE
CREATE TABLE IF NOT EXISTS payments (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(tg_id) ON DELETE CASCADE,
    transaction_id TEXT UNIQUE NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    currency TEXT NOT NULL DEFAULT 'USD',
    payment_method TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

-- Індекси
CREATE INDEX IF NOT EXISTS idx_payments_user_id ON payments(user_id);
CREATE INDEX IF NOT EXISTS idx_payments_transaction_id ON payments(transaction_id);
CREATE INDEX IF NOT EXISTS idx_payments_status ON payments(status);
CREATE INDEX IF NOT EXISTS idx_payments_created_at ON payments(created_at);

-- ════════════════════════════════════════════════════════════════

-- 📊 ANALYTICS TABLE (опціонально)
CREATE TABLE IF NOT EXISTS analytics_events (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(tg_id) ON DELETE CASCADE,
    event_type TEXT NOT NULL,
    event_data JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Індекси
CREATE INDEX IF NOT EXISTS idx_analytics_user_id ON analytics_events(user_id);
CREATE INDEX IF NOT EXISTS idx_analytics_event_type ON analytics_events(event_type);
CREATE INDEX IF NOT EXISTS idx_analytics_created_at ON analytics_events(created_at);

-- ════════════════════════════════════════════════════════════════

-- 🔐 ROW LEVEL SECURITY (RLS) - Опціонально для безпеки
-- Увімкніть RLS для захисту даних

-- ALTER TABLE users ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE subscriptions ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE funnel_progress ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE scheduled_blocks ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE payments ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE analytics_events ENABLE ROW LEVEL SECURITY;

-- Створіть політики доступу за потреби
-- CREATE POLICY "Allow service role full access" ON users
--     FOR ALL USING (auth.role() = 'service_role');

-- ════════════════════════════════════════════════════════════════

-- ✅ ГОТОВО! Тепер ваша база даних налаштована в Supabase
