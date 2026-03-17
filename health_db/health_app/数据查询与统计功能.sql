-- ========================================
-- 数据查询与统计功能 - OpenGauss兼容版
-- ========================================

-- 1. 创建综合健康统计函数
DROP FUNCTION IF EXISTS health.get_comprehensive_stats(INTEGER, DATE, DATE);

CREATE FUNCTION health.get_comprehensive_stats(
    p_user_id INTEGER,
    p_start_date DATE DEFAULT NULL,
    p_end_date DATE DEFAULT NULL
)
RETURNS TABLE (
    stat_category VARCHAR(50),
    stat_name VARCHAR(100),
    stat_value DECIMAL(10,2),
    stat_unit VARCHAR(20),
    comparison VARCHAR(50),
    trend VARCHAR(20)
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_actual_start DATE;
    v_actual_end DATE;
    v_prev_start DATE;
    v_prev_end DATE;
    v_avg_weight_current DECIMAL;
    v_avg_weight_previous DECIMAL;
    v_total_exercise_current INTEGER;
    v_total_exercise_previous INTEGER;
BEGIN
    -- 确定日期范围
    IF p_start_date IS NULL THEN
        v_actual_start := CURRENT_DATE - 30;
    ELSE
        v_actual_start := p_start_date;
    END IF;
    
    IF p_end_date IS NULL THEN
        v_actual_end := CURRENT_DATE;
    ELSE
        v_actual_end := p_end_date;
    END IF;
    
    -- 前一个同期
    v_prev_start := v_actual_start - (v_actual_end - v_actual_start) - 1;
    v_prev_end := v_actual_start - 1;
    
    -- 体重统计
    SELECT AVG(weight) INTO v_avg_weight_current
    FROM health.basic_health_records
    WHERE user_id = p_user_id
      AND record_date BETWEEN v_actual_start AND v_actual_end;
    
    SELECT AVG(weight) INTO v_avg_weight_previous
    FROM health.basic_health_records
    WHERE user_id = p_user_id
      AND record_date BETWEEN v_prev_start AND v_prev_end;
    
    -- 运动统计
    SELECT COALESCE(SUM(duration_minutes), 0) INTO v_total_exercise_current
    FROM health.exercise_records
    WHERE user_id = p_user_id
      AND exercise_date BETWEEN v_actual_start AND v_actual_end;
    
    SELECT COALESCE(SUM(duration_minutes), 0) INTO v_total_exercise_previous
    FROM health.exercise_records
    WHERE user_id = p_user_id
      AND exercise_date BETWEEN v_prev_start AND v_prev_end;
    
    -- 返回统计结果
    RETURN QUERY
    -- 体重统计
    SELECT 
        '体重'::VARCHAR,
        '平均体重'::VARCHAR,
        COALESCE(v_avg_weight_current, 0),
        'kg'::VARCHAR,
        CASE 
            WHEN v_avg_weight_previous IS NULL THEN '无对比数据'
            ELSE format('上月同期: %s kg', ROUND(v_avg_weight_previous, 2))
        END,
        CASE 
            WHEN v_avg_weight_previous IS NULL THEN 'N/A'
            WHEN v_avg_weight_current > v_avg_weight_previous THEN '上升'
            WHEN v_avg_weight_current < v_avg_weight_previous THEN '下降'
            ELSE '持平'
        END
    
    UNION ALL
    
    -- 血压统计
    SELECT 
        '血压',
        '平均收缩压',
        COALESCE((SELECT AVG(systolic_pressure) 
                  FROM health.basic_health_records 
                  WHERE user_id = p_user_id 
                    AND record_date BETWEEN v_actual_start AND v_actual_end), 0),
        'mmHg',
        '健康范围: 90-140 mmHg',
        CASE 
            WHEN (SELECT AVG(systolic_pressure) 
                  FROM health.basic_health_records 
                  WHERE user_id = p_user_id 
                    AND record_date BETWEEN v_actual_start AND v_actual_end) > 140 THEN '偏高'
            WHEN (SELECT AVG(systolic_pressure) 
                  FROM health.basic_health_records 
                  WHERE user_id = p_user_id 
                    AND record_date BETWEEN v_actual_start AND v_actual_end) < 90 THEN '偏低'
            ELSE '正常'
        END
    
    UNION ALL
    
    -- 运动统计
    SELECT 
        '运动',
        '总运动时长',
        v_total_exercise_current::DECIMAL,
        '分钟',
        CASE 
            WHEN v_total_exercise_previous = 0 THEN '上月同期: 无运动'
            ELSE format('上月同期: %s 分钟', v_total_exercise_previous)
        END,
        CASE 
            WHEN v_total_exercise_previous = 0 THEN 'N/A'
            WHEN v_total_exercise_current > v_total_exercise_previous THEN '增加'
            WHEN v_total_exercise_current < v_total_exercise_previous THEN '减少'
            ELSE '持平'
        END
    
    UNION ALL
    
    -- 饮食统计
    SELECT 
        '饮食',
        '平均每日热量',
        COALESCE((SELECT AVG(daily_calories) 
                  FROM (SELECT SUM(total_calories) as daily_calories
                        FROM health.diet_records
                        WHERE user_id = p_user_id
                          AND meal_time::DATE BETWEEN v_actual_start AND v_actual_end
                        GROUP BY meal_time::DATE) t), 0),
        '千卡',
        '建议: 1500-2500 千卡/天',
        CASE 
            WHEN (SELECT AVG(daily_calories) 
                  FROM (SELECT SUM(total_calories) as daily_calories
                        FROM health.diet_records
                        WHERE user_id = p_user_id
                          AND meal_time::DATE BETWEEN v_actual_start AND v_actual_end
                        GROUP BY meal_time::DATE) t) > 2500 THEN '偏高'
            WHEN (SELECT AVG(daily_calories) 
                  FROM (SELECT SUM(total_calories) as daily_calories
                        FROM health.diet_records
                        WHERE user_id = p_user_id
                          AND meal_time::DATE BETWEEN v_actual_start AND v_actual_end
                        GROUP BY meal_time::DATE) t) < 1500 THEN '偏低'
            ELSE '适中'
        END;
END;
$$;

COMMENT ON FUNCTION health.get_comprehensive_stats(INTEGER, DATE, DATE) 
IS '获取综合健康统计信息';

-- 2. 创建数据导出函数
DROP FUNCTION IF EXISTS health.export_health_data(INTEGER, DATE, DATE);

CREATE FUNCTION health.export_health_data(
    p_user_id INTEGER,
    p_start_date DATE DEFAULT NULL,
    p_end_date DATE DEFAULT NULL
)
RETURNS TABLE (
    data_type VARCHAR(20),
    record_date DATE,
    metric_name VARCHAR(50),
    metric_value DECIMAL(10,2),
    metric_unit VARCHAR(20)
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_actual_start DATE;
    v_actual_end DATE;
BEGIN
    -- 确定日期范围
    IF p_start_date IS NULL THEN
        v_actual_start := CURRENT_DATE - 365; -- 默认最近一年
    ELSE
        v_actual_start := p_start_date;
    END IF;
    
    IF p_end_date IS NULL THEN
        v_actual_end := CURRENT_DATE;
    ELSE
        v_actual_end := p_end_date;
    END IF;
    
    -- 返回健康记录数据
    RETURN QUERY
    SELECT 
        'health'::VARCHAR as data_type,
        record_date,
        '体重'::VARCHAR,
        weight,
        'kg'::VARCHAR
    FROM health.basic_health_records
    WHERE user_id = p_user_id
      AND record_date BETWEEN v_actual_start AND v_actual_end
      AND weight IS NOT NULL
    
    UNION ALL
    
    SELECT 
        'health'::VARCHAR,
        record_date,
        'BMI',
        bmi,
        ''
    FROM health.basic_health_records
    WHERE user_id = p_user_id
      AND record_date BETWEEN v_actual_start AND v_actual_end
      AND bmi IS NOT NULL
    
    UNION ALL
    
    SELECT 
        'health'::VARCHAR,
        record_date,
        '收缩压',
        systolic_pressure::DECIMAL,
        'mmHg'
    FROM health.basic_health_records
    WHERE user_id = p_user_id
      AND record_date BETWEEN v_actual_start AND v_actual_end
      AND systolic_pressure IS NOT NULL
    
    UNION ALL
    
    -- 运动数据
    SELECT 
        'exercise'::VARCHAR,
        exercise_date,
        '运动时长',
        duration_minutes::DECIMAL,
        '分钟'
    FROM health.exercise_records
    WHERE user_id = p_user_id
      AND exercise_date BETWEEN v_actual_start AND v_actual_end
    
    UNION ALL
    
    SELECT 
        'exercise'::VARCHAR,
        exercise_date,
        '消耗热量',
        calories_burned::DECIMAL,
        '千卡'
    FROM health.exercise_records
    WHERE user_id = p_user_id
      AND exercise_date BETWEEN v_actual_start AND v_actual_end
      AND calories_burned IS NOT NULL
    
    UNION ALL
    
    -- 饮食数据
    SELECT 
        'diet'::VARCHAR,
        meal_time::DATE,
        '摄入热量',
        SUM(total_calories),
        '千卡'
    FROM health.diet_records
    WHERE user_id = p_user_id
      AND meal_time::DATE BETWEEN v_actual_start AND v_actual_end
    GROUP BY meal_time::DATE
    
    ORDER BY data_type, record_date DESC;
END;
$$;

COMMENT ON FUNCTION health.export_health_data(INTEGER, DATE, DATE) 
IS '导出健康数据为结构化格式';

-- 3. 创建健康数据对比函数
DROP FUNCTION IF EXISTS health.compare_periods(INTEGER, DATE, DATE, DATE, DATE);

CREATE FUNCTION health.compare_periods(
    p_user_id INTEGER,
    p_period1_start DATE,
    p_period1_end DATE,
    p_period2_start DATE DEFAULT NULL,
    p_period2_end DATE DEFAULT NULL
)
RETURNS TABLE (
    metric VARCHAR(50),
    period1_value DECIMAL(10,2),
    period2_value DECIMAL(10,2),
    change_value DECIMAL(10,2),
    change_percent DECIMAL(5,2),
    comparison TEXT
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_weight1 DECIMAL;
    v_weight2 DECIMAL;
    v_bmi1 DECIMAL;
    v_bmi2 DECIMAL;
    v_exercise1 INTEGER;
    v_exercise2 INTEGER;
    v_diet1 DECIMAL;
    v_diet2 DECIMAL;
BEGIN
    -- 如果第二期间为空，则使用最近的同等时长期间
    IF p_period2_start IS NULL THEN
        p_period2_start := p_period1_start - (p_period1_end - p_period1_start) - 1;
        p_period2_end := p_period1_start - 1;
    END IF;
    
    -- 获取第一期数据
    SELECT AVG(weight), AVG(bmi) INTO v_weight1, v_bmi1
    FROM health.basic_health_records
    WHERE user_id = p_user_id
      AND record_date BETWEEN p_period1_start AND p_period1_end;
    
    SELECT COALESCE(SUM(duration_minutes), 0) INTO v_exercise1
    FROM health.exercise_records
    WHERE user_id = p_user_id
      AND exercise_date BETWEEN p_period1_start AND p_period1_end;
    
    SELECT COALESCE(AVG(daily_calories), 0) INTO v_diet1
    FROM (SELECT SUM(total_calories) as daily_calories
          FROM health.diet_records
          WHERE user_id = p_user_id
            AND meal_time::DATE BETWEEN p_period1_start AND p_period1_end
          GROUP BY meal_time::DATE) t;
    
    -- 获取第二期数据
    SELECT AVG(weight), AVG(bmi) INTO v_weight2, v_bmi2
    FROM health.basic_health_records
    WHERE user_id = p_user_id
      AND record_date BETWEEN p_period2_start AND p_period2_end;
    
    SELECT COALESCE(SUM(duration_minutes), 0) INTO v_exercise2
    FROM health.exercise_records
    WHERE user_id = p_user_id
      AND exercise_date BETWEEN p_period2_start AND p_period2_end;
    
    SELECT COALESCE(AVG(daily_calories), 0) INTO v_diet2
    FROM (SELECT SUM(total_calories) as daily_calories
          FROM health.diet_records
          WHERE user_id = p_user_id
            AND meal_time::DATE BETWEEN p_period2_start AND p_period2_end
          GROUP BY meal_time::DATE) t;
    
    -- 返回对比结果
    RETURN QUERY
    SELECT 
        '平均体重'::VARCHAR,
        COALESCE(v_weight1, 0),
        COALESCE(v_weight2, 0),
        COALESCE(v_weight1, 0) - COALESCE(v_weight2, 0),
        CASE 
            WHEN COALESCE(v_weight2, 0) = 0 THEN 0
            ELSE ROUND((COALESCE(v_weight1, 0) - COALESCE(v_weight2, 0)) * 100.0 / COALESCE(v_weight2, 0), 2)
        END,
        CASE 
            WHEN COALESCE(v_weight1, 0) > COALESCE(v_weight2, 0) THEN '增加'
            WHEN COALESCE(v_weight1, 0) < COALESCE(v_weight2, 0) THEN '减少'
            ELSE '无变化'
        END
    
    UNION ALL
    
    SELECT 
        '平均BMI',
        COALESCE(v_bmi1, 0),
        COALESCE(v_bmi2, 0),
        COALESCE(v_bmi1, 0) - COALESCE(v_bmi2, 0),
        CASE 
            WHEN COALESCE(v_bmi2, 0) = 0 THEN 0
            ELSE ROUND((COALESCE(v_bmi1, 0) - COALESCE(v_bmi2, 0)) * 100.0 / COALESCE(v_bmi2, 0), 2)
        END,
        CASE 
            WHEN COALESCE(v_bmi1, 0) > 24 THEN '超重'
            WHEN COALESCE(v_bmi1, 0) < 18.5 THEN '偏瘦'
            ELSE '正常'
        END
    
    UNION ALL
    
    SELECT 
        '运动总时长',
        v_exercise1::DECIMAL,
        v_exercise2::DECIMAL,
        (v_exercise1 - v_exercise2)::DECIMAL,
        CASE 
            WHEN v_exercise2 = 0 THEN 0
            ELSE ROUND((v_exercise1 - v_exercise2) * 100.0 / v_exercise2, 2)
        END,
        CASE 
            WHEN v_exercise1 > v_exercise2 THEN '运动量增加'
            WHEN v_exercise1 < v_exercise2 THEN '运动量减少'
            ELSE '运动量持平'
        END
    
    UNION ALL
    
    SELECT 
        '平均每日热量',
        COALESCE(v_diet1, 0),
        COALESCE(v_diet2, 0),
        COALESCE(v_diet1, 0) - COALESCE(v_diet2, 0),
        CASE 
            WHEN COALESCE(v_diet2, 0) = 0 THEN 0
            ELSE ROUND((COALESCE(v_diet1, 0) - COALESCE(v_diet2, 0)) * 100.0 / COALESCE(v_diet2, 0), 2)
        END,
        CASE 
            WHEN COALESCE(v_diet1, 0) > 2500 THEN '摄入偏高'
            WHEN COALESCE(v_diet1, 0) < 1500 THEN '摄入偏低'
            ELSE '摄入适中'
        END;
END;
$$;

COMMENT ON FUNCTION health.compare_periods(INTEGER, DATE, DATE, DATE, DATE) 
IS '对比两个时间段的健康数据';

-- 4. 创建健康提醒查询函数
DROP FUNCTION IF EXISTS health.get_health_reminders(INTEGER);

CREATE FUNCTION health.get_health_reminders(p_user_id INTEGER)
RETURNS TABLE (
    reminder_type VARCHAR(50),
    reminder_message TEXT,
    priority INTEGER,
    action_suggestion TEXT
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_latest_weight DECIMAL;
    v_latest_bmi DECIMAL;
    v_latest_systolic INTEGER;
    v_latest_diastolic INTEGER;
    v_exercise_7d INTEGER;
    v_sleep_7d DECIMAL;
    v_diet_days_7d INTEGER;
BEGIN
    -- 获取最新健康数据
    SELECT weight, bmi, systolic_pressure, diastolic_pressure 
    INTO v_latest_weight, v_latest_bmi, v_latest_systolic, v_latest_diastolic
    FROM health.basic_health_records
    WHERE user_id = p_user_id
    ORDER BY record_date DESC
    LIMIT 1;
    
    -- 获取7天运动数据
    SELECT COALESCE(SUM(duration_minutes), 0) INTO v_exercise_7d
    FROM health.exercise_records
    WHERE user_id = p_user_id
      AND exercise_date >= CURRENT_DATE - 7;
    
    -- 获取7天平均睡眠
    SELECT COALESCE(AVG(sleep_hours), 0) INTO v_sleep_7d
    FROM health.basic_health_records
    WHERE user_id = p_user_id
      AND record_date >= CURRENT_DATE - 7
      AND sleep_hours IS NOT NULL;
    
    -- 获取7天饮食记录天数
    SELECT COUNT(DISTINCT meal_time::DATE) INTO v_diet_days_7d
    FROM health.diet_records
    WHERE user_id = p_user_id
      AND meal_time::DATE >= CURRENT_DATE - 7;
    
    -- 生成提醒
    RETURN QUERY
    -- BMI提醒
    SELECT 
        'BMI提醒'::VARCHAR,
        CASE 
            WHEN v_latest_bmi > 28 THEN '您的BMI指数显示肥胖，建议咨询医生制定减重计划'
            WHEN v_latest_bmi > 24 THEN '您的BMI指数显示超重，建议控制饮食增加运动'
            WHEN v_latest_bmi < 18.5 THEN '您的BMI指数显示偏瘦，建议增加营养摄入'
            ELSE '您的BMI指数在正常范围内，继续保持'
        END,
        CASE 
            WHEN v_latest_bmi > 28 OR v_latest_bmi < 17 THEN 1
            WHEN v_latest_bmi > 24 OR v_latest_bmi < 18.5 THEN 2
            ELSE 3
        END,
        CASE 
            WHEN v_latest_bmi > 24 THEN '建议每周减重0.5-1kg，控制每日热量摄入'
            WHEN v_latest_bmi < 18.5 THEN '建议增加蛋白质摄入，适度力量训练'
            ELSE '保持当前健康习惯'
        END
    
    UNION ALL
    
    -- 运动提醒
    SELECT 
        '运动提醒',
        CASE 
            WHEN v_exercise_7d = 0 THEN '最近一周没有运动记录'
            WHEN v_exercise_7d < 150 THEN format('最近一周运动时长%s分钟，建议达到150分钟', v_exercise_7d)
            ELSE format('最近一周运动时长%s分钟，运动量充足', v_exercise_7d)
        END,
        CASE 
            WHEN v_exercise_7d = 0 THEN 1
            WHEN v_exercise_7d < 150 THEN 2
            ELSE 3
        END,
        CASE 
            WHEN v_exercise_7d = 0 THEN '建议从每天15分钟快走开始'
            WHEN v_exercise_7d < 150 THEN '建议增加有氧运动时间'
            ELSE '建议增加力量训练'
        END
    
    UNION ALL
    
    -- 血压提醒
    SELECT 
        '血压提醒',
        CASE 
            WHEN v_latest_systolic > 140 OR v_latest_diastolic > 90 THEN 
                format('血压偏高：%s/%s mmHg，建议监测血压', v_latest_systolic, v_latest_diastolic)
            WHEN v_latest_systolic < 90 OR v_latest_diastolic < 60 THEN 
                format('血压偏低：%s/%s mmHg', v_latest_systolic, v_latest_diastolic)
            ELSE format('血压正常：%s/%s mmHg', v_latest_systolic, v_latest_diastolic)
        END,
        CASE 
            WHEN v_latest_systolic > 160 OR v_latest_diastolic > 100 THEN 1
            WHEN v_latest_systolic > 140 OR v_latest_diastolic > 90 THEN 2
            ELSE 3
        END,
        CASE 
            WHEN v_latest_systolic > 140 THEN '建议低盐饮食，定期监测血压'
            WHEN v_latest_systolic < 90 THEN '建议适当增加水分摄入'
            ELSE '继续保持健康生活习惯'
        END
    
    UNION ALL
    
    -- 睡眠提醒
    SELECT 
        '睡眠提醒',
        CASE 
            WHEN v_sleep_7d < 6 THEN format('最近平均睡眠%s小时，睡眠不足', ROUND(v_sleep_7d, 1))
            WHEN v_sleep_7d > 9 THEN format('最近平均睡眠%s小时，睡眠时间偏长', ROUND(v_sleep_7d, 1))
            ELSE format('最近平均睡眠%s小时，睡眠良好', ROUND(v_sleep_7d, 1))
        END,
        CASE 
            WHEN v_sleep_7d < 5 OR v_sleep_7d > 10 THEN 1
            WHEN v_sleep_7d < 6 OR v_sleep_7d > 9 THEN 2
            ELSE 3
        END,
        CASE 
            WHEN v_sleep_7d < 6 THEN '建议建立规律的睡眠时间，避免睡前使用电子设备'
            WHEN v_sleep_7d > 9 THEN '建议适度增加日间活动量'
            ELSE '保持良好睡眠习惯'
        END
    
    UNION ALL
    
    -- 饮食记录提醒
    SELECT 
        '饮食记录提醒',
        CASE 
            WHEN v_diet_days_7d = 0 THEN '最近一周没有饮食记录'
            WHEN v_diet_days_7d < 4 THEN format('最近一周记录了%s天饮食', v_diet_days_7d)
            ELSE format('最近一周记录了%s天饮食，记录良好', v_diet_days_7d)
        END,
        CASE 
            WHEN v_diet_days_7d = 0 THEN 2
            WHEN v_diet_days_7d < 4 THEN 3
            ELSE 4
        END,
        CASE 
            WHEN v_diet_days_7d < 4 THEN '建议每日记录饮食，帮助了解营养摄入'
            ELSE '继续保持饮食记录习惯'
        END
    
    ORDER BY priority, reminder_type;
END;
$$;

COMMENT ON FUNCTION health.get_health_reminders(INTEGER) 
IS '获取个性化健康提醒';

-- 5. 创建数据完整性检查函数
DROP FUNCTION IF EXISTS health.check_data_integrity(INTEGER, DATE, DATE);

CREATE FUNCTION health.check_data_integrity(
    p_user_id INTEGER,
    p_start_date DATE DEFAULT NULL,
    p_end_date DATE DEFAULT NULL
)
RETURNS TABLE (
    check_item VARCHAR(100),
    status VARCHAR(20),
    details TEXT,
    suggestion TEXT
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_actual_start DATE;
    v_actual_end DATE;
    v_missing_days INTEGER;
    v_inconsistent_records INTEGER;
    v_avg_interval DECIMAL;
BEGIN
    -- 确定日期范围
    IF p_start_date IS NULL THEN
        v_actual_start := CURRENT_DATE - 30;
    ELSE
        v_actual_start := p_start_date;
    END IF;
    
    IF p_end_date IS NULL THEN
        v_actual_end := CURRENT_DATE;
    ELSE
        v_actual_end := p_end_date;
    END IF;
    
    -- 检查数据完整性
    RETURN QUERY
    -- 检查健康记录连续性
    WITH date_series AS (
        SELECT generate_series(v_actual_start, v_actual_end, '1 day'::interval)::DATE as date
    )
    SELECT 
        '健康记录连续性'::VARCHAR,
        CASE 
            WHEN COUNT(DISTINCT b.record_date) >= (v_actual_end - v_actual_start + 1) * 0.7 THEN '良好'
            WHEN COUNT(DISTINCT b.record_date) >= (v_actual_end - v_actual_start + 1) * 0.3 THEN '一般'
            ELSE '不足'
        END,
        format('在%s天中有%s天记录了健康数据', 
               v_actual_end - v_actual_start + 1,
               COUNT(DISTINCT b.record_date)),
        CASE 
            WHEN COUNT(DISTINCT b.record_date) < (v_actual_end - v_actual_start + 1) * 0.3 
            THEN '建议每日记录健康数据'
            ELSE '继续保持良好的记录习惯'
        END
    FROM date_series ds
    LEFT JOIN health.basic_health_records b ON ds.date = b.record_date AND b.user_id = p_user_id
    
    UNION ALL
    
    -- 检查体重数据合理性
    SELECT 
        '体重数据合理性',
        CASE 
            WHEN COUNT(*) = 0 THEN '无数据'
            WHEN MAX(weight) - MIN(weight) > 10 THEN '波动较大'
            WHEN COUNT(*) < 5 THEN '数据量不足'
            ELSE '合理'
        END,
        CASE 
            WHEN COUNT(*) = 0 THEN '暂无体重记录'
            ELSE format('体重范围: %s-%s kg, 记录次数: %s', 
                       ROUND(MIN(weight), 1), ROUND(MAX(weight), 1), COUNT(*))
        END,
        CASE 
            WHEN MAX(weight) - MIN(weight) > 10 THEN '建议保持体重稳定，咨询专业人士'
            WHEN COUNT(*) < 5 THEN '建议增加体重记录频率'
            ELSE '体重数据记录良好'
        END
    FROM health.basic_health_records
    WHERE user_id = p_user_id
      AND record_date BETWEEN v_actual_start AND v_actual_end
      AND weight IS NOT NULL
    
    UNION ALL
    
    -- 检查运动数据完整性
    SELECT 
        '运动记录完整性',
        CASE 
            WHEN COUNT(*) = 0 THEN '无记录'
            WHEN COUNT(DISTINCT exercise_date) >= 3 THEN '良好'
            ELSE '不足'
        END,
        format('运动记录: %s次, 涉及%s天', COUNT(*), COUNT(DISTINCT exercise_date)),
        CASE 
            WHEN COUNT(*) = 0 THEN '建议开始记录运动'
            WHEN COUNT(DISTINCT exercise_date) < 3 THEN '建议增加运动频率'
            ELSE '运动记录良好'
        END
    FROM health.exercise_records
    WHERE user_id = p_user_id
      AND exercise_date BETWEEN v_actual_start AND v_actual_end
    
    UNION ALL
    
    -- 检查饮食记录完整性
    SELECT 
        '饮食记录完整性',
        CASE 
            WHEN COUNT(*) = 0 THEN '无记录'
            WHEN COUNT(DISTINCT meal_time::DATE) >= 5 THEN '良好'
            WHEN COUNT(DISTINCT meal_time::DATE) >= 3 THEN '一般'
            ELSE '不足'
        END,
        format('饮食记录: %s条, 涉及%s天', COUNT(*), COUNT(DISTINCT meal_time::DATE)),
        CASE 
            WHEN COUNT(*) = 0 THEN '建议开始记录饮食'
            WHEN COUNT(DISTINCT meal_time::DATE) < 3 THEN '建议每日记录饮食'
            ELSE '饮食记录良好'
        END
    FROM health.diet_records
    WHERE user_id = p_user_id
      AND meal_time::DATE BETWEEN v_actual_start AND v_actual_end
    
    ORDER BY 
        CASE status 
            WHEN '无数据' THEN 1
            WHEN '不足' THEN 2
            WHEN '一般' THEN 3
            WHEN '合理' THEN 4
            WHEN '良好' THEN 5
            ELSE 6
        END;
END;
$$;

COMMENT ON FUNCTION health.check_data_integrity(INTEGER, DATE, DATE) 
IS '检查数据完整性';

-- 6. 创建快速统计函数
DROP FUNCTION IF EXISTS health.quick_stats(INTEGER);

CREATE FUNCTION health.quick_stats(p_user_id INTEGER)
RETURNS TABLE (
    stat_name VARCHAR(50),
    stat_value TEXT,
    icon VARCHAR(10)
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    -- 最近体重
    SELECT 
        '最近体重',
        COALESCE((SELECT format('%s kg', ROUND(weight, 1))
                  FROM health.basic_health_records
                  WHERE user_id = p_user_id
                  ORDER BY record_date DESC
                  LIMIT 1), '未记录'),
        '⚖️'
    
    UNION ALL
    
    -- 最近BMI
    SELECT 
        'BMI指数',
        COALESCE((SELECT format('%s (%s)', ROUND(bmi, 1), 
                               CASE 
                                   WHEN bmi < 18.5 THEN '偏瘦'
                                   WHEN bmi BETWEEN 18.5 AND 23.9 THEN '正常'
                                   WHEN bmi BETWEEN 24 AND 27.9 THEN '超重'
                                   ELSE '肥胖'
                               END)
                  FROM health.basic_health_records
                  WHERE user_id = p_user_id
                  ORDER BY record_date DESC
                  LIMIT 1), '未记录'),
        '📊'
    
    UNION ALL
    
    -- 本周运动
    SELECT 
        '本周运动',
        COALESCE((SELECT format('%s 分钟', SUM(duration_minutes))
                  FROM health.exercise_records
                  WHERE user_id = p_user_id
                    AND exercise_date >= CURRENT_DATE - EXTRACT(DOW FROM CURRENT_DATE)::INTEGER), '0'),
        '🏃'
    
    UNION ALL
    
    -- 今日饮食
    SELECT 
        '今日饮食',
        COALESCE((SELECT format('%s 千卡', SUM(total_calories))
                  FROM health.diet_records
                  WHERE user_id = p_user_id
                    AND meal_time::DATE = CURRENT_DATE), '未记录'),
        '🍎'
    
    UNION ALL
    
    -- 连续记录天数
    SELECT 
        '连续记录',
        (SELECT 
            CASE 
                WHEN COUNT(*) = 0 THEN '0天'
                ELSE format('%s天', COUNT(*))
            END
         FROM (
             SELECT record_date,
                    record_date - ROW_NUMBER() OVER (ORDER BY record_date) * INTERVAL '1 day' as grp
             FROM health.basic_health_records
             WHERE user_id = p_user_id
               AND record_date >= CURRENT_DATE - 30
         ) t
         GROUP BY grp
         ORDER BY COUNT(*) DESC
         LIMIT 1),
        '📅';
END;
$$;

COMMENT ON FUNCTION health.quick_stats(INTEGER) 
IS '获取快速统计数据';