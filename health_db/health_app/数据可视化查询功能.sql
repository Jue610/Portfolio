-- 1. 创建健康指标时间序列视图
DROP VIEW IF EXISTS health.health_metrics_timeseries;

CREATE VIEW health.health_metrics_timeseries AS
SELECT 
    user_id,
    record_date,
    weight,
    bmi,
    systolic_pressure,
    diastolic_pressure,
    heart_rate,
    sleep_hours,
    -- 7日移动平均（简化版）
    (SELECT AVG(weight) 
     FROM health.basic_health_records b2 
     WHERE b2.user_id = b1.user_id 
       AND b2.record_date BETWEEN b1.record_date - 6 AND b1.record_date) AS weight_7d_avg,
    -- 体重变化
    weight - LAG(weight) OVER (
        PARTITION BY user_id 
        ORDER BY record_date
    ) AS weight_daily_change
FROM health.basic_health_records b1
ORDER BY user_id, record_date DESC;

COMMENT ON VIEW health.health_metrics_timeseries IS '健康指标时间序列数据视图';

-- 2. 创建健康仪表板视图
DROP VIEW IF EXISTS health.health_dashboard;

CREATE VIEW health.health_dashboard AS
WITH latest_health AS (
    SELECT 
        user_id,
        weight,
        bmi,
        systolic_pressure,
        diastolic_pressure,
        record_date
    FROM (
        SELECT 
            user_id,
            weight,
            bmi,
            systolic_pressure,
            diastolic_pressure,
            record_date,
            ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY record_date DESC) as rn
        FROM health.basic_health_records
    ) t
    WHERE rn = 1
),
weekly_stats AS (
    SELECT 
        user_id,
        COUNT(*) as health_records_7d
    FROM health.basic_health_records
    WHERE record_date >= CURRENT_DATE - 7
    GROUP BY user_id
),
exercise_stats AS (
    SELECT 
        user_id,
        SUM(duration_minutes) as exercise_minutes_7d
    FROM health.exercise_records
    WHERE exercise_date >= CURRENT_DATE - 7
    GROUP BY user_id
)
SELECT 
    u.user_id,
    u.full_name,
    u.gender,
    EXTRACT(YEAR FROM AGE(CURRENT_DATE, u.birth_date)) as age,
    lh.weight as current_weight,
    lh.bmi as current_bmi,
    CASE 
        WHEN lh.bmi < 18.5 THEN '偏瘦'
        WHEN lh.bmi BETWEEN 18.5 AND 23.9 THEN '正常'
        WHEN lh.bmi BETWEEN 24 AND 27.9 THEN '超重'
        WHEN lh.bmi >= 28 THEN '肥胖'
        ELSE '未知'
    END as bmi_category,
    COALESCE(ws.health_records_7d, 0) as records_this_week,
    COALESCE(es.exercise_minutes_7d, 0) as exercise_minutes_week,
    -- 健康评分（简化版）
    CASE 
        WHEN lh.bmi BETWEEN 18.5 AND 23.9 AND COALESCE(es.exercise_minutes_7d, 0) >= 150 THEN '优秀'
        WHEN lh.bmi BETWEEN 18.5 AND 24.9 AND COALESCE(es.exercise_minutes_7d, 0) >= 75 THEN '良好'
        ELSE '待改善'
    END as health_status
FROM health.users u
LEFT JOIN latest_health lh ON u.user_id = lh.user_id
LEFT JOIN weekly_stats ws ON u.user_id = ws.user_id
LEFT JOIN exercise_stats es ON u.user_id = es.user_id
WHERE u.is_active = TRUE;

COMMENT ON VIEW health.health_dashboard IS '健康仪表板视图';

-- 3. 创建趋势分析函数
DROP FUNCTION IF EXISTS health.analyze_health_trends(INTEGER, VARCHAR, INTEGER);

CREATE FUNCTION health.analyze_health_trends(
    p_user_id INTEGER,
    p_metric VARCHAR,
    p_days_back INTEGER DEFAULT 90
)
RETURNS TABLE (
    record_date DATE,
    metric_value DECIMAL,
    moving_avg DECIMAL,
    trend VARCHAR
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    WITH metric_data AS (
        SELECT 
            record_date,
            CASE p_metric
                WHEN 'weight' THEN weight
                WHEN 'bmi' THEN bmi
                WHEN 'systolic' THEN systolic_pressure::DECIMAL
                WHEN 'diastolic' THEN diastolic_pressure::DECIMAL
                WHEN 'heart_rate' THEN heart_rate::DECIMAL
                WHEN 'sleep' THEN sleep_hours
                ELSE 0
            END as value
        FROM health.basic_health_records
        WHERE user_id = p_user_id
          AND record_date >= CURRENT_DATE - p_days_back
    )
    SELECT 
        md.record_date,
        md.value,
        (
            SELECT AVG(value)
            FROM metric_data md2
            WHERE md2.record_date BETWEEN md.record_date - 6 AND md.record_date
        ) as moving_avg,
        CASE 
            WHEN md.value > LAG(md.value) OVER (ORDER BY md.record_date) THEN '上升'
            WHEN md.value < LAG(md.value) OVER (ORDER BY md.record_date) THEN '下降'
            ELSE '稳定'
        END as trend
    FROM metric_data md
    ORDER BY md.record_date;
END;
$$;

COMMENT ON FUNCTION health.analyze_health_trends(INTEGER, VARCHAR, INTEGER) 
IS '分析健康指标趋势';

-- 4. 创建月度健康统计视图
DROP VIEW IF EXISTS health.monthly_health_stats;

CREATE VIEW health.monthly_health_stats AS
SELECT 
    user_id,
    EXTRACT(YEAR FROM record_date) as year,
    EXTRACT(MONTH FROM record_date) as month,
    COUNT(*) as record_count,
    AVG(weight) as avg_weight,
    MIN(weight) as min_weight,
    MAX(weight) as max_weight,
    AVG(bmi) as avg_bmi,
    AVG(systolic_pressure) as avg_systolic,
    AVG(diastolic_pressure) as avg_diastolic,
    AVG(heart_rate) as avg_heart_rate
FROM health.basic_health_records
GROUP BY user_id, EXTRACT(YEAR FROM record_date), EXTRACT(MONTH FROM record_date)
ORDER BY year DESC, month DESC;

COMMENT ON VIEW health.monthly_health_stats IS '月度健康统计视图';

-- 5. 创建运动热量统计视图
DROP VIEW IF EXISTS health.exercise_calorie_summary;

CREATE VIEW health.exercise_calorie_summary AS
SELECT 
    er.user_id,
    er.exercise_date,
    er.exercise_type,
    er.duration_minutes,
    er.calories_burned,
    -- 累计热量消耗
    SUM(er.calories_burned) OVER (
        PARTITION BY er.user_id 
        ORDER BY er.exercise_date
    ) as cumulative_calories,
    -- 7日移动平均
    AVG(er.calories_burned) OVER (
        PARTITION BY er.user_id 
        ORDER BY er.exercise_date 
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ) as calories_7d_avg
FROM health.exercise_records er
ORDER BY er.user_id, er.exercise_date DESC;

COMMENT ON VIEW health.exercise_calorie_summary IS '运动热量统计视图';

-- 6. 创建饮食热量分布视图
DROP VIEW IF EXISTS health.diet_calorie_distribution;

CREATE VIEW health.diet_calorie_distribution AS
SELECT 
    dr.user_id,
    to_char(dr.meal_time, 'YYYY-MM-DD') as diet_date,
    dr.meal_type,
    SUM(dr.total_calories) as total_calories,
    COUNT(*) as food_items,
    -- 各餐次热量占比
    ROUND(SUM(dr.total_calories) * 100.0 / NULLIF(
        SUM(SUM(dr.total_calories)) OVER (PARTITION BY dr.user_id, to_char(dr.meal_time, 'YYYY-MM-DD')), 0
    ), 1) as meal_percentage
FROM health.diet_records dr
GROUP BY dr.user_id, to_char(dr.meal_time, 'YYYY-MM-DD'), dr.meal_type
ORDER BY diet_date DESC, 
    CASE dr.meal_type
        WHEN '早餐' THEN 1
        WHEN '午餐' THEN 2
        WHEN '晚餐' THEN 3
        ELSE 4
    END;

COMMENT ON VIEW health.diet_calorie_distribution IS '饮食热量分布视图';

-- 7. 创建BMI分布视图
DROP VIEW IF EXISTS health.bmi_distribution_view;

CREATE VIEW health.bmi_distribution_view AS
SELECT 
    user_id,
    CASE 
        WHEN bmi < 18.5 THEN '偏瘦'
        WHEN bmi BETWEEN 18.5 AND 23.9 THEN '正常'
        WHEN bmi BETWEEN 24 AND 27.9 THEN '超重'
        WHEN bmi BETWEEN 28 AND 31.9 THEN '肥胖'
        WHEN bmi >= 32 THEN '严重肥胖'
        ELSE '未知'
    END as bmi_category,
    COUNT(*) as count_in_category,
    MIN(bmi) as min_bmi_in_category,
    MAX(bmi) as max_bmi_in_category,
    AVG(bmi) as avg_bmi_in_category
FROM health.basic_health_records
WHERE bmi IS NOT NULL
GROUP BY user_id, 
    CASE 
        WHEN bmi < 18.5 THEN '偏瘦'
        WHEN bmi BETWEEN 18.5 AND 23.9 THEN '正常'
        WHEN bmi BETWEEN 24 AND 27.9 THEN '超重'
        WHEN bmi BETWEEN 28 AND 31.9 THEN '肥胖'
        WHEN bmi >= 32 THEN '严重肥胖'
        ELSE '未知'
    END
ORDER BY user_id, 
    CASE 
        WHEN bmi_category = '偏瘦' THEN 1
        WHEN bmi_category = '正常' THEN 2
        WHEN bmi_category = '超重' THEN 3
        WHEN bmi_category = '肥胖' THEN 4
        WHEN bmi_category = '严重肥胖' THEN 5
        ELSE 6
    END;

COMMENT ON VIEW health.bmi_distribution_view IS 'BMI分布视图';

-- 8. 创建血压分布视图
DROP VIEW IF EXISTS health.blood_pressure_view;

CREATE VIEW health.blood_pressure_view AS
SELECT 
    user_id,
    record_date,
    systolic_pressure,
    diastolic_pressure,
    CASE 
        WHEN systolic_pressure < 90 OR diastolic_pressure < 60 THEN '低血压'
        WHEN systolic_pressure <= 120 AND diastolic_pressure <= 80 THEN '正常'
        WHEN systolic_pressure <= 129 AND diastolic_pressure <= 84 THEN '正常高值'
        WHEN systolic_pressure <= 139 OR diastolic_pressure <= 89 THEN '高血压1级'
        WHEN systolic_pressure <= 159 OR diastolic_pressure <= 99 THEN '高血压2级'
        ELSE '高血压3级'
    END as bp_category,
    systolic_pressure - diastolic_pressure as pulse_pressure
FROM health.basic_health_records
WHERE systolic_pressure IS NOT NULL 
  AND diastolic_pressure IS NOT NULL
ORDER BY user_id, record_date DESC;

COMMENT ON VIEW health.blood_pressure_view IS '血压分布视图';

-- 9. 创建睡眠质量视图
DROP VIEW IF EXISTS health.sleep_quality_view;

CREATE VIEW health.sleep_quality_view AS
SELECT 
    user_id,
    record_date,
    sleep_hours,
    CASE 
        WHEN sleep_hours < 6 THEN '睡眠不足'
        WHEN sleep_hours BETWEEN 6 AND 6.9 THEN '睡眠较短'
        WHEN sleep_hours BETWEEN 7 AND 7.9 THEN '睡眠良好'
        WHEN sleep_hours BETWEEN 8 AND 8.9 THEN '睡眠优秀'
        WHEN sleep_hours >= 9 THEN '睡眠过长'
        ELSE '无记录'
    END as sleep_quality,
    -- 7日平均睡眠
    AVG(sleep_hours) OVER (
        PARTITION BY user_id 
        ORDER BY record_date 
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ) as sleep_7d_avg
FROM health.basic_health_records
WHERE sleep_hours IS NOT NULL
ORDER BY user_id, record_date DESC;

COMMENT ON VIEW health.sleep_quality_view IS '睡眠质量视图';

-- 10. 创建综合健康评分函数
DROP FUNCTION IF EXISTS health.calculate_health_score(INTEGER);

CREATE FUNCTION health.calculate_health_score(p_user_id INTEGER)
RETURNS TABLE (
    category VARCHAR(50),
    score INTEGER,
    max_score INTEGER,
    percentage DECIMAL(5,2),
    comment TEXT
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_bmi_score INTEGER;
    v_exercise_score INTEGER;
    v_sleep_score INTEGER;
    v_bp_score INTEGER;
    v_total_score INTEGER;
BEGIN
    -- BMI评分 (30分)
    SELECT 
        CASE 
            WHEN bmi BETWEEN 18.5 AND 23.9 THEN 30
            WHEN bmi BETWEEN 18 AND 18.4 OR bmi BETWEEN 24 AND 24.9 THEN 25
            WHEN bmi BETWEEN 17 AND 17.9 OR bmi BETWEEN 25 AND 27.9 THEN 20
            WHEN bmi BETWEEN 16 AND 16.9 OR bmi BETWEEN 28 AND 29.9 THEN 15
            ELSE 10
        END INTO v_bmi_score
    FROM health.basic_health_records
    WHERE user_id = p_user_id
    ORDER BY record_date DESC
    LIMIT 1;
    
    -- 运动评分 (30分)
    SELECT 
        CASE 
            WHEN SUM(duration_minutes) >= 150 THEN 30
            WHEN SUM(duration_minutes) >= 120 THEN 25
            WHEN SUM(duration_minutes) >= 90 THEN 20
            WHEN SUM(duration_minutes) >= 60 THEN 15
            ELSE 10
        END INTO v_exercise_score
    FROM health.exercise_records
    WHERE user_id = p_user_id
      AND exercise_date >= CURRENT_DATE - 7;
    
    -- 睡眠评分 (20分)
    SELECT 
        CASE 
            WHEN AVG(sleep_hours) BETWEEN 7 AND 8 THEN 20
            WHEN AVG(sleep_hours) BETWEEN 6.5 AND 6.9 OR AVG(sleep_hours) BETWEEN 8.1 AND 8.5 THEN 15
            WHEN AVG(sleep_hours) BETWEEN 6 AND 6.4 OR AVG(sleep_hours) BETWEEN 8.6 AND 9 THEN 10
            ELSE 5
        END INTO v_sleep_score
    FROM health.basic_health_records
    WHERE user_id = p_user_id
      AND record_date >= CURRENT_DATE - 7
      AND sleep_hours IS NOT NULL;
    
    -- 血压评分 (20分)
    SELECT 
        CASE 
            WHEN systolic_pressure <= 120 AND diastolic_pressure <= 80 THEN 20
            WHEN systolic_pressure <= 129 AND diastolic_pressure <= 84 THEN 15
            WHEN systolic_pressure <= 139 OR diastolic_pressure <= 89 THEN 10
            ELSE 5
        END INTO v_bp_score
    FROM health.basic_health_records
    WHERE user_id = p_user_id
    ORDER BY record_date DESC
    LIMIT 1;
    
    -- 处理空值
    v_bmi_score := COALESCE(v_bmi_score, 15);
    v_exercise_score := COALESCE(v_exercise_score, 10);
    v_sleep_score := COALESCE(v_sleep_score, 10);
    v_bp_score := COALESCE(v_bp_score, 10);
    
    v_total_score := v_bmi_score + v_exercise_score + v_sleep_score + v_bp_score;
    
    -- 返回各维度评分
    RETURN QUERY
    SELECT 'BMI指数'::VARCHAR, v_bmi_score, 30, 
           ROUND(v_bmi_score * 100.0 / 30, 2),
           CASE 
               WHEN v_bmi_score >= 25 THEN '理想'
               WHEN v_bmi_score >= 20 THEN '正常'
               ELSE '需改善'
           END
    UNION ALL
    SELECT '运动状况'::VARCHAR, v_exercise_score, 30,
           ROUND(v_exercise_score * 100.0 / 30, 2),
           CASE 
               WHEN v_exercise_score >= 25 THEN '活跃'
               WHEN v_exercise_score >= 20 THEN '适中'
               ELSE '不足'
           END
    UNION ALL
    SELECT '睡眠质量'::VARCHAR, v_sleep_score, 20,
           ROUND(v_sleep_score * 100.0 / 20, 2),
           CASE 
               WHEN v_sleep_score >= 15 THEN '良好'
               WHEN v_sleep_score >= 10 THEN '一般'
               ELSE '需改善'
           END
    UNION ALL
    SELECT '血压状况'::VARCHAR, v_bp_score, 20,
           ROUND(v_bp_score * 100.0 / 20, 2),
           CASE 
               WHEN v_bp_score >= 15 THEN '正常'
               WHEN v_bp_score >= 10 THEN '偏高'
               ELSE '需关注'
           END
    UNION ALL
    SELECT '综合评分'::VARCHAR, v_total_score, 100,
           ROUND(v_total_score * 100.0 / 100, 2),
           CASE 
               WHEN v_total_score >= 85 THEN '优秀'
               WHEN v_total_score >= 70 THEN '良好'
               WHEN v_total_score >= 60 THEN '一般'
               ELSE '需改善'
           END;
END;
$$;

COMMENT ON FUNCTION health.calculate_health_score(INTEGER) 
IS '计算综合健康评分';

-- 11. 创建数据导出视图
DROP VIEW IF EXISTS health.data_export_view;

CREATE VIEW health.data_export_view AS
SELECT 
    'health_records' as data_type,
    user_id,
    to_char(record_date, 'YYYY-MM-DD') as date,
    weight,
    bmi,
    systolic_pressure,
    diastolic_pressure,
    heart_rate,
    sleep_hours
FROM health.basic_health_records

UNION ALL

SELECT 
    'exercise_records' as data_type,
    user_id,
    to_char(exercise_date, 'YYYY-MM-DD') as date,
    NULL as weight,
    NULL as bmi,
    NULL as systolic_pressure,
    NULL as diastolic_pressure,
    NULL as heart_rate,
    NULL as sleep_hours
FROM health.exercise_records

UNION ALL

SELECT 
    'diet_records' as data_type,
    user_id,
    to_char(meal_time, 'YYYY-MM-DD') as date,
    NULL as weight,
    NULL as bmi,
    NULL as systolic_pressure,
    NULL as diastolic_pressure,
    NULL as heart_rate,
    NULL as sleep_hours
FROM health.diet_records
ORDER BY data_type, user_id, date DESC;

COMMENT ON VIEW health.data_export_view IS '数据导出视图';