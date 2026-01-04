-- ════════════════════════════════════════════════════════════════
-- 🗄️ SUPABASE DATABASE SCHEMA
-- ════════════════════════════════════════════════════════════════
-- Створіть ці таблиці в Supabase SQL Editor
-- ════════════════════════════════════════════════════════════════

-- 👤 USERS TABLE
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    tg_id BIGINT UNIQUE NOT NULL,
    username TEXT,
    email TEXT,
    name TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Індекси для швидкого пошуку
CREATE INDEX IF NOT EXISTS idx_users_tg_id ON users(tg_id);
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);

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
