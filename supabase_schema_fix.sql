-- ============================================================
-- SUPABASE SCHEMA FIX
-- Виправлення структури таблиць для правильної синхронізації
-- ============================================================

-- 1. Додаємо колонку promo_code в таблицю influencers (якщо немає)
-- Це поле зберігає промокод інфлюенсера
ALTER TABLE influencers 
ADD COLUMN IF NOT EXISTS promo_code TEXT;

-- 2. Робимо колонку promo NULLABLE (зараз вона NOT NULL)
-- Багато інфлюенсерів не мають промокоду
ALTER TABLE influencers 
ALTER COLUMN promo DROP NOT NULL;

-- 3. Видаляємо foreign key constraint з user_orders на users
-- Щоб можна було зберігати замовлення навіть якщо користувача немає в users
ALTER TABLE user_orders 
DROP CONSTRAINT IF EXISTS user_orders_tg_id_fkey;

-- 4. Видаляємо foreign key constraint з influencers на users
-- Щоб можна було зберігати інфлюенсерів навіть якщо користувача немає в users
ALTER TABLE influencers 
DROP CONSTRAINT IF EXISTS influencers_tg_id_fkey;

-- ============================================================
-- ПЕРЕВІРКА (виконай після застосування змін вище)
-- ============================================================

-- Перевірка структури user_orders:
-- SELECT column_name, data_type, is_nullable 
-- FROM information_schema.columns 
-- WHERE table_name = 'user_orders';

-- Перевірка структури influencers:
-- SELECT column_name, data_type, is_nullable 
-- FROM information_schema.columns 
-- WHERE table_name = 'influencers';

-- Перевірка constraints:
-- SELECT constraint_name, constraint_type 
-- FROM information_schema.table_constraints 
-- WHERE table_name IN ('user_orders', 'influencers');
