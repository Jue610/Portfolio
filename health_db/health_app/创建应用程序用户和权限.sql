-- 1. 创建应用程序用户
CREATE USER health_app WITH PASSWORD 'HealthApp@2025';
GRANT CONNECT ON DATABASE health_db TO health_app;
GRANT USAGE ON SCHEMA health TO health_app;

-- 2. 授予表权限
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA health TO health_app;

-- 3. 授予序列权限（用于自增主键）
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA health TO health_app;

-- 4. 授予函数执行权限
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA health TO health_app;

-- 5. 授予视图查询权限
GRANT SELECT ON ALL TABLES IN SCHEMA health TO health_app;  -- 包括视图
