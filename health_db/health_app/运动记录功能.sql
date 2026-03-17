-- 1. 创建药物数据库表
CREATE TABLE IF NOT EXISTS health.medication_database (
    medication_id SERIAL PRIMARY KEY,
    medication_name VARCHAR(100) NOT NULL,
    generic_name VARCHAR(100),
    medication_type VARCHAR(50),
    dosage_form VARCHAR(50),
    common_dosage VARCHAR(100),
    instructions TEXT,
    side_effects TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE health.medication_database IS '常见药物信息数据库';

-- 2. 插入示例药物数据
INSERT INTO health.medication_database (medication_name, generic_name, medication_type, common_dosage)
SELECT '阿司匹林', '乙酰水杨酸', '解热镇痛药', '100mg 每日一次'
WHERE NOT EXISTS (SELECT 1 FROM health.medication_database WHERE medication_name = '阿司匹林');

INSERT INTO health.medication_database (medication_name, generic_name, medication_type, common_dosage)
SELECT '布洛芬', '布洛芬', '非甾体抗炎药', '200mg 每6小时一次'
WHERE NOT EXISTS (SELECT 1 FROM health.medication_database WHERE medication_name = '布洛芬');

INSERT INTO health.medication_database (medication_name, generic_name, medication_type, common_dosage)
SELECT '氨氯地平', '氨氯地平', '降压药', '5mg 每日一次'
WHERE NOT EXISTS (SELECT 1 FROM health.medication_database WHERE medication_name = '氨氯地平');

INSERT INTO health.medication_database (medication_name, generic_name, medication_type, common_dosage)
SELECT '二甲双胍', '二甲双胍', '降糖药', '500mg 每日三次'
WHERE NOT EXISTS (SELECT 1 FROM health.medication_database WHERE medication_name = '二甲双胍');

INSERT INTO health.medication_database (medication_name, generic_name, medication_type, common_dosage)
SELECT '头孢克肟', '头孢克肟', '抗生素', '100mg 每日两次'
WHERE NOT EXISTS (SELECT 1 FROM health.medication_database WHERE medication_name = '头孢克肟');

-- 3. 创建医疗提醒表
CREATE TABLE IF NOT EXISTS health.medical_reminders (
    reminder_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES health.users(user_id) ON DELETE CASCADE,
    medication_name VARCHAR(100) NOT NULL,
    dosage VARCHAR(50),
    frequency VARCHAR(50),
    start_date DATE NOT NULL,
    end_date DATE,
    reminder_time TIME,
    is_active BOOLEAN DEFAULT TRUE,
    last_reminded_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE health.medical_reminders IS '医疗提醒表';

-- 4. 创建症状追踪表
CREATE TABLE IF NOT EXISTS health.symptom_tracker (
    symptom_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES health.users(user_id) ON DELETE CASCADE,
    symptom_date DATE NOT NULL DEFAULT CURRENT_DATE,
    symptom_time TIME DEFAULT CURRENT_TIME,
    symptom_name VARCHAR(100) NOT NULL,
    severity INTEGER CHECK (severity BETWEEN 1 AND 10),
    body_part VARCHAR(50),
    duration_minutes INTEGER,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE health.symptom_tracker IS '症状追踪表';

-- 5. 创建医疗历史时间线视图
DROP VIEW IF EXISTS health.medical_history_timeline;

CREATE VIEW health.medical_history_timeline AS
SELECT 
    mr.user_id,
    mr.record_date,
    mr.record_type,
    mr.hospital_name,
    mr.doctor_name,
    mr.diagnosis,
    mr.medication_name,
    (CURRENT_DATE - mr.record_date) AS days_ago,
    CASE 
        WHEN mr.record_type IN ('手术', '就诊') THEN '重要医疗事件'
        WHEN mr.record_type = '检查' THEN '检查结果'
        WHEN mr.record_type = '用药' THEN '药物治疗'
        ELSE '其他记录'
    END AS category
FROM health.medical_records mr
ORDER BY mr.record_date DESC;

COMMENT ON VIEW health.medical_history_timeline IS '医疗历史时间线视图';

-- 6. 创建症状统计视图
DROP VIEW IF EXISTS health.symptom_statistics;

CREATE VIEW health.symptom_statistics AS
SELECT 
    st.user_id,
    st.symptom_name,
    COUNT(*) AS occurrence_count,
    MIN(st.symptom_date) AS first_occurrence,
    MAX(st.symptom_date) AS last_occurrence,
    AVG(st.severity) AS avg_severity,
    MAX(st.severity) AS max_severity
FROM health.symptom_tracker st
GROUP BY st.user_id, st.symptom_name;

COMMENT ON VIEW health.symptom_statistics IS '症状统计视图';

-- 7. 创建药物搜索函数
DROP FUNCTION IF EXISTS health.search_medication(VARCHAR);

CREATE FUNCTION health.search_medication(p_search_term VARCHAR)
RETURNS TABLE (
    medication_id INTEGER,
    medication_name VARCHAR(100),
    generic_name VARCHAR(100),
    medication_type VARCHAR(50),
    common_dosage VARCHAR(100)
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT 
        md.medication_id,
        md.medication_name,
        md.generic_name,
        md.medication_type,
        md.common_dosage
    FROM health.medication_database md
    WHERE md.medication_name LIKE '%' || p_search_term || '%'
       OR md.generic_name LIKE '%' || p_search_term || '%'
    ORDER BY md.medication_name
    LIMIT 20;
END;
$$;

COMMENT ON FUNCTION health.search_medication(VARCHAR) IS '搜索药物信息';

-- 8. 创建添加医疗提醒函数
DROP FUNCTION IF EXISTS health.add_medical_reminder(INTEGER, VARCHAR, VARCHAR, VARCHAR, DATE, DATE, TIME);

CREATE FUNCTION health.add_medical_reminder(
    p_user_id INTEGER,
    p_medication_name VARCHAR,
    p_dosage VARCHAR,
    p_frequency VARCHAR,
    p_start_date DATE,
    p_end_date DATE DEFAULT NULL,
    p_reminder_time TIME DEFAULT '08:00:00'
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_reminder_id INTEGER;
BEGIN
    INSERT INTO health.medical_reminders (
        user_id,
        medication_name,
        dosage,
        frequency,
        start_date,
        end_date,
        reminder_time,
        is_active
    ) VALUES (
        p_user_id,
        p_medication_name,
        p_dosage,
        p_frequency,
        p_start_date,
        p_end_date,
        p_reminder_time,
        TRUE
    ) RETURNING reminder_id INTO v_reminder_id;
    
    RETURN v_reminder_id;
EXCEPTION
    WHEN OTHERS THEN
        RETURN -1;
END;
$$;

COMMENT ON FUNCTION health.add_medical_reminder(INTEGER, VARCHAR, VARCHAR, VARCHAR, DATE, DATE, TIME) 
IS '添加医疗提醒';

-- 9. 创建症状记录函数
DROP FUNCTION IF EXISTS health.record_symptom(INTEGER, VARCHAR, INTEGER, VARCHAR, INTEGER, TEXT);

CREATE FUNCTION health.record_symptom(
    p_user_id INTEGER,
    p_symptom_name VARCHAR,
    p_severity INTEGER DEFAULT 5,
    p_body_part VARCHAR DEFAULT NULL,
    p_duration_minutes INTEGER DEFAULT NULL,
    p_notes TEXT DEFAULT NULL
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_symptom_id INTEGER;
BEGIN
    INSERT INTO health.symptom_tracker (
        user_id,
        symptom_name,
        severity,
        body_part,
        duration_minutes,
        notes
    ) VALUES (
        p_user_id,
        p_symptom_name,
        p_severity,
        p_body_part,
        p_duration_minutes,
        p_notes
    ) RETURNING symptom_id INTO v_symptom_id;
    
    RETURN v_symptom_id;
EXCEPTION
    WHEN OTHERS THEN
        RETURN -1;
END;
$$;

COMMENT ON FUNCTION health.record_symptom(INTEGER, VARCHAR, INTEGER, VARCHAR, INTEGER, TEXT) 
IS '记录症状';

-- 10. 创建今日提醒查询函数
DROP FUNCTION IF EXISTS health.get_today_reminders(INTEGER);

CREATE FUNCTION health.get_today_reminders(p_user_id INTEGER DEFAULT NULL)
RETURNS TABLE (
    reminder_id INTEGER,
    user_id INTEGER,
    medication_name VARCHAR(100),
    dosage VARCHAR(50),
    frequency VARCHAR(50),
    reminder_time TIME,
    is_overdue BOOLEAN
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT 
        mr.reminder_id,
        mr.user_id,
        mr.medication_name,
        mr.dosage,
        mr.frequency,
        mr.reminder_time,
        CASE 
            WHEN mr.reminder_time < CURRENT_TIME THEN TRUE
            ELSE FALSE
        END AS is_overdue
    FROM health.medical_reminders mr
    WHERE mr.is_active = TRUE
      AND mr.start_date <= CURRENT_DATE
      AND (mr.end_date IS NULL OR mr.end_date >= CURRENT_DATE)
      AND (p_user_id IS NULL OR mr.user_id = p_user_id)
    ORDER BY mr.reminder_time;
END;
$$;

COMMENT ON FUNCTION health.get_today_reminders(INTEGER) 
IS '获取今日医疗提醒';

-- 11. 创建医疗统计函数
DROP FUNCTION IF EXISTS health.get_medical_stats(INTEGER, INTEGER);

CREATE FUNCTION health.get_medical_stats(
    p_user_id INTEGER,
    p_months_back INTEGER DEFAULT 12
)
RETURNS TABLE (
    record_type VARCHAR(20),
    record_count INTEGER,
    last_record_date DATE,
    upcoming_appointments INTEGER
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT 
        mr.record_type::VARCHAR,
        COUNT(*)::INTEGER,
        MAX(mr.record_date)::DATE,
        COUNT(CASE WHEN mr.next_appointment >= CURRENT_DATE THEN 1 END)::INTEGER
    FROM health.medical_records mr
    WHERE mr.user_id = p_user_id
      AND mr.record_date >= CURRENT_DATE - (p_months_back * INTERVAL '1 month')
    GROUP BY mr.record_type
    ORDER BY record_count DESC;
END;
$$;

COMMENT ON FUNCTION health.get_medical_stats(INTEGER, INTEGER) 
IS '获取医疗统计数据';

-- 12. 创建症状模式分析视图
DROP VIEW IF EXISTS health.symptom_patterns;

CREATE VIEW health.symptom_patterns AS
SELECT 
    st.user_id,
    st.symptom_name,
    EXTRACT(HOUR FROM st.symptom_time) AS hour_of_day,
    COUNT(*) AS occurrence_count,
    AVG(st.severity) AS avg_severity
FROM health.symptom_tracker st
GROUP BY st.user_id, st.symptom_name, EXTRACT(HOUR FROM st.symptom_time)
HAVING COUNT(*) >= 2
ORDER BY st.user_id, st.symptom_name, hour_of_day;

COMMENT ON VIEW health.symptom_patterns IS '症状发生时间模式分析';

-- 13. 创建更新提醒状态函数
DROP FUNCTION IF EXISTS health.update_reminder_status(INTEGER, BOOLEAN);

CREATE FUNCTION health.update_reminder_status(
    p_reminder_id INTEGER,
    p_is_active BOOLEAN
)
RETURNS BOOLEAN
LANGUAGE plpgsql
AS $$
DECLARE
    v_updated BOOLEAN := FALSE;
BEGIN
    UPDATE health.medical_reminders 
    SET 
        is_active = p_is_active,
        last_reminded_at = CASE 
            WHEN p_is_active = FALSE THEN CURRENT_TIMESTAMP
            ELSE last_reminded_at
        END
    WHERE reminder_id = p_reminder_id;
    
    IF FOUND THEN
        v_updated := TRUE;
    END IF;
    
    RETURN v_updated;
EXCEPTION
    WHEN OTHERS THEN
        RETURN FALSE;
END;
$$;

COMMENT ON FUNCTION health.update_reminder_status(INTEGER, BOOLEAN) 
IS '更新提醒状态';

-- 14. 输出部署完成信息
SELECT '=========================================' as message;
SELECT '医疗功能增强部署完成！' as message;
SELECT '=========================================' as message;
SELECT '新增功能：' as message;
SELECT '1. 药物数据库 (medication_database)' as message;
SELECT '2. 医疗提醒表 (medical_reminders)' as message;
SELECT '3. 症状追踪表 (symptom_tracker)' as message;
SELECT '4. 医疗历史时间线视图 (medical_history_timeline)' as message;
SELECT '5. 症状统计视图 (symptom_statistics)' as message;
SELECT '6. 药物搜索函数 (search_medication)' as message;
SELECT '7. 添加提醒函数 (add_medical_reminder)' as message;
SELECT '8. 记录症状函数 (record_symptom)' as message;
SELECT '9. 今日提醒查询函数 (get_today_reminders)' as message;
SELECT '10. 医疗统计函数 (get_medical_stats)' as message;
SELECT '11. 症状模式分析视图 (symptom_patterns)' as message;
SELECT '12. 更新提醒状态函数 (update_reminder_status)' as message;
SELECT '=========================================' as message;
SELECT '测试命令：' as message;
SELECT 'SELECT * FROM health.medication_database LIMIT 5;' as message;
SELECT 'SELECT * FROM health.search_medication(''阿司匹林'');' as message;
SELECT 'SELECT * FROM health.medical_history_timeline LIMIT 5;' as message;
SELECT '=========================================' as message;