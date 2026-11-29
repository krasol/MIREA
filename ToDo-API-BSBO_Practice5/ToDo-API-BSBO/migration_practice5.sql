-- Supabase SQL Editor: выполнить ВЕСЬ файл. Не удаляет ни одной задачи.
-- Старым задачам без срока назначаем учебные даты: +3 / +7 дней (UTC).
BEGIN;
ALTER TABLE public.tasks ADD COLUMN IF NOT EXISTS deadline_at DATE;
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema='public' AND table_name='tasks' AND column_name='is_urgent') THEN
        EXECUTE 'UPDATE public.tasks SET deadline_at = (now() AT TIME ZONE ''UTC'')::date + CASE WHEN is_urgent THEN 3 ELSE 7 END WHERE deadline_at IS NULL';
    ELSE
        UPDATE public.tasks SET deadline_at = (now() AT TIME ZONE 'UTC')::date + 7 WHERE deadline_at IS NULL;
    END IF;
END $$;
ALTER TABLE public.tasks ALTER COLUMN deadline_at SET NOT NULL;
-- Эти два поля вычисляются по актуальной дате, а не хранят устаревшие значения.
ALTER TABLE public.tasks DROP COLUMN IF EXISTS is_urgent;
ALTER TABLE public.tasks DROP COLUMN IF EXISTS quadrant;
ALTER TABLE public.tasks ENABLE ROW LEVEL SECURITY;
COMMIT;
SELECT id, title, is_important, completed, deadline_at,
       deadline_at - (now() AT TIME ZONE 'UTC')::date AS days_until_deadline,
       CASE WHEN is_important THEN CASE WHEN deadline_at <= (now() AT TIME ZONE 'UTC')::date + 3 THEN 'Q1' ELSE 'Q2' END
            ELSE CASE WHEN deadline_at <= (now() AT TIME ZONE 'UTC')::date + 3 THEN 'Q3' ELSE 'Q4' END END AS quadrant
FROM public.tasks ORDER BY id;
