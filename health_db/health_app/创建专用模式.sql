DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = 'health') THEN
        EXECUTE 'CREATE SCHEMA health';
        RAISE NOTICE 'Schema health created successfully';
    ELSE
        RAISE NOTICE 'Schema health already exists';
    END IF;
END $$;

COMMENT ON SCHEMA health IS '个人健康管理系统数据模式';