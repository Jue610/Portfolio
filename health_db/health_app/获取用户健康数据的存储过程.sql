-- 健康数据查询函数
CREATE OR REPLACE FUNCTION health.get_user_health_data(
    p_user_id INTEGER,
    p_start_date DATE DEFAULT CURRENT_DATE - INTERVAL '30 days',
    p_end_date DATE DEFAULT CURRENT_DATE
)
RETURNS TABLE (
    record_id INTEGER,
    record_date DATE,
    record_time TIME,
    weight DECIMAL(5,2),
    systolic_pressure INTEGER,
    diastolic_pressure INTEGER,
    heart_rate INTEGER,
    bmi DECIMAL(4,2),
    bmi_category VARCHAR(20),
    sleep_hours DECIMAL(3,1),
    notes TEXT,
    created_at TIMESTAMP
)
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    RETURN QUERY
    SELECT 
        b.record_id,
        b.record_date,
        b.record_time,
        b.weight,
        b.systolic_pressure,
        b.diastolic_pressure,
        b.heart_rate,
        b.bmi,
        health.get_bmi_category(b.bmi)::VARCHAR(20),
        b.sleep_hours,
        b.notes,
        b.created_at
    FROM health.basic_health_records b
    WHERE b.user_id = p_user_id
        AND b.record_date BETWEEN p_start_date AND p_end_date
    ORDER BY b.record_date DESC, b.record_time DESC;
END;
$$;

COMMENT ON FUNCTION health.get_user_health_data(INTEGER, DATE, DATE) 
IS '获取用户指定时间范围的健康数据，支持默认参数';

DO $$
BEGIN
    -- 检查索引是否已存在
    IF NOT EXISTS (
        SELECT 1 FROM pg_indexes 
        WHERE schemaname = 'health' 
        AND tablename = 'basic_health_records' 
        AND indexname = 'idx_bhr_user_date_composite'
    ) THEN
        -- 创建索引
        EXECUTE 'CREATE INDEX idx_bhr_user_date_composite ON health.basic_health_records(user_id, record_date DESC, record_time DESC)';
        RAISE NOTICE '索引创建成功';
    END IF;
END $$;