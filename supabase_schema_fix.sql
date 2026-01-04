-- ============================================================
-- SUPABASE SCHEMA FIX
-- Виправлення структури таблиць для правильної синхронізації
-- ============================================================

-- 1. Додаємо UNIQUE constraint на tg_id в таблиці user_orders
-- Це дозволить використовувати on_conflict='tg_id' при upsert
ALTER TABLE user_orders 
ADD CONSTRAINT user_orders_tg_id_unique UNIQUE (tg_id);

-- 2. Додаємо колонку promo_code в таблицю influencers
-- Це поле зберігає промокод інфлюенсера
ALTER TABLE influencers 
ADD COLUMN IF NOT EXISTS promo_code TEXT;

-- 3. Перевірка: показуємо структуру таблиць
-- Виконайте ці команди окремо після застосування змін вище:

-- SELECT column_name, data_type, is_nullable 
-- FROM information_schema.columns 
-- WHERE table_name = 'user_orders';

-- SELECT column_name, data_type, is_nullable 
-- FROM information_schema.columns 
-- WHERE table_name = 'influencers';

-- SELECT constraint_name, constraint_type 
-- FROM information_schema.table_constraints 
-- WHERE table_name = 'user_orders';
