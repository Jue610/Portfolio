-- 1. 创建健康报告存储表
CREATE TABLE IF NOT EXISTS health.health_reports (
    report_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES health.users(user_id) ON DELETE CASCADE,
    report_type VARCHAR(20) NOT NULL,
    report_period_start DATE NOT NULL,
    report_period_end DATE NOT NULL,
    report_title VARCHAR(200),
    report_summary TEXT,
    health_metrics JSONB,
    exercise_data JSONB,
    diet_data JSONB,
    medical_data JSONB,
    recommendations TEXT,
    is_generated BOOLEAN DEFAULT FALSE,
    is_viewed BOOLEAN DEFAULT FALSE,
    viewed_at TIMESTAMP,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE health.health_reports IS '健康报告存储表';

-- 2. 创建报告模板表（简化版）
CREATE TABLE IF NOT EXISTS health.report_templates (
    template_id SERIAL PRIMARY KEY,
    template_name VARCHAR(100) NOT NULL,
    template_type VARCHAR(20) NOT NULL,
    template_content TEXT NOT NULL
);

COMMENT ON TABLE health.report_templates IS '报告模板表';

-- 3. 插入默认报告模板
INSERT INTO health.report_templates (template_name, template_type, template_content)
SELECT '周度健康报告模板', 'weekly', '健康周报模板'
WHERE NOT EXISTS (SELECT 1 FROM health.report_templates WHERE template_name = '周度健康报告模板');

INSERT INTO health.report_templates (template_name, template_type, template_content)
SELECT '月度健康报告模板', 'monthly', '健康月报模板'
WHERE NOT EXISTS (SELECT 1 FROM health.report_templates WHERE template_name = '月度健康报告模板');

-- 4. 修正的周度健康报告生成函数
DROP FUNCTION IF EXISTS health.generate_weekly_report(INTEGER, DATE);

CREATE FUNCTION health.generate_weekly_report(
    p_user_id INTEGER,
    p_week_start DATE DEFAULT NULL
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_week_start DATE;
    v_week_end DATE;
    v_report_id INTEGER;
    v_avg_weight DECIMAL;
    v_avg_bmi DECIMAL;
    v_exercise_data JSONB;
    v_diet_data JSONB;
BEGIN
    -- 确定报告周期（默认上周）
    IF p_week_start IS NULL THEN
        v_week_start := CURRENT_DATE - 7;
    ELSE
        v_week_start := p_week_start;
    END IF;
    v_week_end := v_week_start + 6;
    
    RAISE NOTICE '为用户 % 生成周度健康报告 (% 至 %)', p_user_id, v_week_start, v_week_end;
    
    -- 收集健康指标数据
    SELECT 
        AVG(weight),
        AVG(bmi)
    INTO 
        v_avg_weight,
        v_avg_bmi
    FROM health.basic_health_records
    WHERE user_id = p_user_id
      AND record_date BETWEEN v_week_start AND v_week_end;
    
    -- 收集运动数据
    SELECT jsonb_build_object(
        'sessions', COUNT(*),
        'total_minutes', COALESCE(SUM(duration_minutes), 0),
        'total_calories', COALESCE(SUM(calories_burned), 0)
    ) INTO v_exercise_data
    FROM health.exercise_records
    WHERE user_id = p_user_id
      AND exercise_date BETWEEN v_week_start AND v_week_end;
    
    -- 修正：不使用DATE函数
    SELECT jsonb_build_object(
        'record_days', (
            SELECT COUNT(DISTINCT to_char(meal_time, 'YYYY-MM-DD'))
            FROM health.diet_records
            WHERE user_id = p_user_id
              AND meal_time::DATE BETWEEN v_week_start AND v_week_end
        ),
        'total_calories', COALESCE(SUM(total_calories), 0)
    ) INTO v_diet_data
    FROM health.diet_records
    WHERE user_id = p_user_id
      AND meal_time::DATE BETWEEN v_week_start AND v_week_end;
    
    -- 生成健康建议
    DECLARE
        v_recommendations TEXT := '';
    BEGIN
        IF v_avg_bmi > 24 THEN
            v_recommendations := '建议适当控制饮食，增加运动量。';
        ELSIF v_avg_bmi < 18.5 THEN
            v_recommendations := '建议适当增加营养摄入。';
        END IF;
        
        IF (v_exercise_data->>'total_minutes')::INTEGER < 150 THEN
            v_recommendations := v_recommendations || ' 建议每周保持150分钟中等强度运动。';
        END IF;
        
        IF v_recommendations = '' THEN
            v_recommendations := '继续保持良好的生活习惯';
        END IF;
    
        -- 插入报告记录
        INSERT INTO health.health_reports (
            user_id,
            report_type,
            report_period_start,
            report_period_end,
            report_title,
            report_summary,
            health_metrics,
            exercise_data,
            diet_data,
            recommendations,
            is_generated
        ) VALUES (
            p_user_id,
            'weekly',
            v_week_start,
            v_week_end,
            '周度健康报告',
            format('用户 %s 的周度健康分析报告', p_user_id),
            jsonb_build_object(
                'avg_weight', COALESCE(v_avg_weight, 0),
                'avg_bmi', COALESCE(v_avg_bmi, 0)
            ),
            v_exercise_data,
            v_diet_data,
            v_recommendations,
            TRUE
        ) RETURNING report_id INTO v_report_id;
    END;
    
    RETURN v_report_id;
EXCEPTION
    WHEN OTHERS THEN
        RAISE NOTICE '生成周度报告失败: %', SQLERRM;
        RETURN -1;
END;
$$;

COMMENT ON FUNCTION health.generate_weekly_report(INTEGER, DATE) 
IS '生成周度健康报告，返回报告ID';

-- 5. 修正的月度健康报告生成函数
DROP FUNCTION IF EXISTS health.generate_monthly_report(INTEGER, DATE);

CREATE FUNCTION health.generate_monthly_report(
    p_user_id INTEGER,
    p_month DATE DEFAULT NULL
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_month_start DATE;
    v_month_end DATE;
    v_report_id INTEGER;
    v_health_metrics JSONB;
    v_achievements TEXT;
BEGIN
    -- 确定报告月份（默认上月）
    IF p_month IS NULL THEN
        -- 获取上个月的第一天
        v_month_start := DATE_TRUNC('month', CURRENT_DATE - INTERVAL '1 month')::DATE;
    ELSE
        v_month_start := DATE_TRUNC('month', p_month)::DATE;
    END IF;
    v_month_end := v_month_start + INTERVAL '1 month' - INTERVAL '1 day';
    
    RAISE NOTICE '为用户 % 生成月度健康报告 (% 至 %)', 
        p_user_id, v_month_start, v_month_end;
    
    -- 收集健康指标
    SELECT jsonb_build_object(
        'record_days', (
            SELECT COUNT(DISTINCT record_date)
            FROM health.basic_health_records
            WHERE user_id = p_user_id
              AND record_date BETWEEN v_month_start AND v_month_end
        ),
        'weight_trend', (
            SELECT CASE 
                WHEN MAX(weight) - MIN(weight) > 0 THEN '上升'
                WHEN MAX(weight) - MIN(weight) < 0 THEN '下降'
                ELSE '稳定'
            END
            FROM health.basic_health_records
            WHERE user_id = p_user_id
              AND record_date BETWEEN v_month_start AND v_month_end
        )
    ) INTO v_health_metrics;
    
    -- 生成成就描述
    v_achievements := '';
    IF (v_health_metrics->>'record_days')::INTEGER >= 15 THEN
        v_achievements := v_achievements || '坚持记录健康数据' || CHR(10);
    END IF;
    
    IF EXISTS (
        SELECT 1 FROM health.exercise_records 
        WHERE user_id = p_user_id 
          AND exercise_date BETWEEN v_month_start AND v_month_end
        HAVING COUNT(*) >= 8
    ) THEN
        v_achievements := v_achievements || '保持规律运动' || CHR(10);
    END IF;
    
    IF v_achievements = '' THEN
        v_achievements := '继续保持健康习惯！';
    END IF;
    
    -- 插入报告记录
    INSERT INTO health.health_reports (
        user_id,
        report_type,
        report_period_start,
        report_period_end,
        report_title,
        report_summary,
        health_metrics,
        exercise_data,
        diet_data,
        recommendations,
        is_generated
    ) VALUES (
        p_user_id,
        'monthly',
        v_month_start,
        v_month_end,
        '月度健康报告',
        format('用户 %s 的月度健康总结报告', p_user_id),
        v_health_metrics,
        (
            SELECT jsonb_build_object(
                'total_sessions', COUNT(*),
                'total_minutes', COALESCE(SUM(duration_minutes), 0),
                'active_days', COUNT(DISTINCT exercise_date)
            )
            FROM health.exercise_records
            WHERE user_id = p_user_id
              AND exercise_date BETWEEN v_month_start AND v_month_end
        ),
        (
            SELECT jsonb_build_object(
                'record_days', (
                    SELECT COUNT(DISTINCT to_char(meal_time, 'YYYY-MM-DD'))
                    FROM health.diet_records
                    WHERE user_id = p_user_id
                      AND meal_time::DATE BETWEEN v_month_start AND v_month_end
                ),
                'food_variety', COUNT(DISTINCT food_name)
            )
            FROM health.diet_records
            WHERE user_id = p_user_id
              AND meal_time::DATE BETWEEN v_month_start AND v_month_end
        ),
        v_achievements,
        TRUE
    ) RETURNING report_id INTO v_report_id;
    
    RETURN v_report_id;
EXCEPTION
    WHEN OTHERS THEN
        RAISE NOTICE '生成月度报告失败: %', SQLERRM;
        RETURN -1;
END;
$$;

COMMENT ON FUNCTION health.generate_monthly_report(INTEGER, DATE) 
IS '生成月度健康报告，返回报告ID';

-- 6. 创建报告查询函数
DROP FUNCTION IF EXISTS health.get_user_reports(INTEGER, VARCHAR, INTEGER);

CREATE FUNCTION health.get_user_reports(
    p_user_id INTEGER,
    p_report_type VARCHAR DEFAULT NULL,
    p_limit INTEGER DEFAULT 10
)
RETURNS TABLE (
    report_id INTEGER,
    report_type VARCHAR(20),
    period_start DATE,
    period_end DATE,
    report_title VARCHAR(200),
    generated_at TIMESTAMP
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT 
        hr.report_id,
        hr.report_type,
        hr.report_period_start,
        hr.report_period_end,
        hr.report_title,
        hr.generated_at
    FROM health.health_reports hr
    WHERE hr.user_id = p_user_id
      AND hr.is_generated = TRUE
      AND (p_report_type IS NULL OR hr.report_type = p_report_type)
    ORDER BY hr.generated_at DESC
    LIMIT p_limit;
END;
$$;

COMMENT ON FUNCTION health.get_user_reports(INTEGER, VARCHAR, INTEGER) 
IS '获取用户健康报告列表';

-- 7. 创建简单测试函数
DROP FUNCTION IF EXISTS health.test_report_generation(INTEGER);

CREATE FUNCTION health.test_report_generation(p_user_id INTEGER DEFAULT 1)
RETURNS TABLE (
    test_name VARCHAR(50),
    test_result VARCHAR(20)
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_report_id INTEGER;
BEGIN
    -- 测试周报生成
    BEGIN
        v_report_id := health.generate_weekly_report(p_user_id, CURRENT_DATE - 7);
        IF v_report_id > 0 THEN
            test_name := '周度报告生成';
            test_result := '通过';
            RETURN NEXT;
        ELSE
            test_name := '周度报告生成';
            test_result := '失败';
            RETURN NEXT;
        END IF;
    EXCEPTION WHEN OTHERS THEN
        test_name := '周度报告生成';
        test_result := '异常';
        RETURN NEXT;
    END;
    
    -- 测试报告查询
    BEGIN
        PERFORM 1 FROM health.get_user_reports(p_user_id) LIMIT 1;
        test_name := '报告查询功能';
        test_result := '通过';
        RETURN NEXT;
    EXCEPTION WHEN OTHERS THEN
        test_name := '报告查询功能';
        test_result := '失败';
        RETURN NEXT;
    END;
END;
$$;

COMMENT ON FUNCTION health.test_report_generation(INTEGER) 
IS '测试报告生成功能';

-- 8. 创建查看报告详情函数
DROP FUNCTION IF EXISTS health.view_report_details(INTEGER);

CREATE FUNCTION health.view_report_details(p_report_id INTEGER)
RETURNS TABLE (
    report_id INTEGER,
    report_type VARCHAR(20),
    period_start DATE,
    period_end DATE,
    report_title VARCHAR(200),
    report_summary TEXT,
    generated_at TIMESTAMP
)
LANGUAGE plpgsql
AS $$
BEGIN
    -- 标记为已查看
    UPDATE health.health_reports 
    SET is_viewed = TRUE, viewed_at = CURRENT_TIMESTAMP
    WHERE report_id = p_report_id;
    
    -- 返回报告详情
    RETURN QUERY
    SELECT 
        hr.report_id,
        hr.report_type,
        hr.report_period_start,
        hr.report_period_end,
        hr.report_title,
        hr.report_summary,
        hr.generated_at
    FROM health.health_reports hr
    WHERE hr.report_id = p_report_id;
END;
$$;

COMMENT ON FUNCTION health.view_report_details(INTEGER) 
IS '查看报告详情';