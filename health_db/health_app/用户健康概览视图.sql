-- 用户健康概览视图
CREATE OR REPLACE VIEW health.user_health_overview AS
SELECT 
    u.user_id,
    u.username,
    u.full_name,
    u.gender,
    u.birth_date,
    EXTRACT(YEAR FROM AGE(CURRENT_DATE, u.birth_date)) AS age,
    u.height,
    
    -- 最近体重
    (SELECT weight FROM health.basic_health_records 
     WHERE user_id = u.user_id 
     ORDER BY record_date DESC LIMIT 1) AS latest_weight,
    
    -- 最近BMI
    (SELECT bmi FROM health.basic_health_records 
     WHERE user_id = u.user_id 
     ORDER BY record_date DESC LIMIT 1) AS latest_bmi,
    
    -- 记录统计
    (SELECT COUNT(*) FROM health.basic_health_records 
     WHERE user_id = u.user_id) AS health_record_count,
    
    -- 最近记录日期
    (SELECT MAX(record_date) FROM health.basic_health_records 
     WHERE user_id = u.user_id) AS last_health_record_date,
    
    -- 运动统计（最近7天）
    COALESCE((
        SELECT SUM(duration_minutes) 
        FROM health.exercise_records 
        WHERE user_id = u.user_id 
        AND exercise_date >= CURRENT_DATE - INTERVAL '7 days'
    ), 0) AS exercise_minutes_last_7d
    
FROM health.users u
WHERE u.is_active = TRUE;

COMMENT ON VIEW health.user_health_overview IS '用户健康概览视图，显示用户基本信息和统计';