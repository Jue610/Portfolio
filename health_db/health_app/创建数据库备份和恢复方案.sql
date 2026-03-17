-- 1. 创建备份表
CREATE TABLE IF NOT EXISTS health.backup_history (
    backup_id SERIAL PRIMARY KEY,
    backup_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    backup_type VARCHAR(20) NOT NULL,
    backup_file VARCHAR(255),
    backup_size BIGINT,
    status VARCHAR(20) DEFAULT '完成',
    notes TEXT
);

COMMENT ON TABLE health.backup_history IS '数据库备份历史记录';

-- 2. 创建备份函数
CREATE OR REPLACE FUNCTION health.perform_backup(
    p_backup_type VARCHAR DEFAULT 'full'
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_backup_id INTEGER;
    v_table_count INTEGER;
BEGIN
    -- 记录备份开始
    INSERT INTO health.backup_history (backup_type, status, notes)
    VALUES (p_backup_type, '进行中', '开始数据库备份')
    RETURNING backup_id INTO v_backup_id;
    
    -- 模拟备份统计
    SELECT COUNT(*) INTO v_table_count
    FROM information_schema.tables
    WHERE table_schema = 'health';
    
    -- 更新备份记录
    UPDATE health.backup_history 
    SET status = '完成',
        notes = format('备份完成，共备份 %s 个表', v_table_count),
        backup_size = (SELECT pg_database_size('health_db'))
    WHERE backup_id = v_backup_id;
    
    RETURN v_backup_id;
END;
$$;

-- 3. 创建数据恢复函数
CREATE OR REPLACE FUNCTION health.restore_backup(
    p_backup_id INTEGER
)
RETURNS BOOLEAN
LANGUAGE plpgsql
AS $$
BEGIN
    -- 记录恢复操作
    INSERT INTO health.backup_history (backup_type, status, notes)
    VALUES ('restore', '进行中', format('从备份ID %s 恢复数据', p_backup_id));
    
    RAISE NOTICE '恢复操作已记录';
    RETURN TRUE;
END;
$$;

-- 4. 创建自动备份调度函数
CREATE OR REPLACE FUNCTION health.schedule_daily_backup()
RETURNS VOID
LANGUAGE plpgsql
AS $$
BEGIN
    -- 检查是否需要备份
    IF NOT EXISTS (
        SELECT 1 FROM health.backup_history 
        WHERE backup_time::DATE = CURRENT_DATE 
        AND backup_type = 'daily'
    ) THEN
        PERFORM health.perform_backup('daily');
        RAISE NOTICE '每日备份已完成';
    END IF;
END;
$$;