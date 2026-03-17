-- BMI计算函数
CREATE OR REPLACE FUNCTION health.calculate_bmi(weight_kg DECIMAL, height_cm DECIMAL)
RETURNS DECIMAL
LANGUAGE plpgsql
IMMUTABLE
AS $$
BEGIN
    IF weight_kg IS NULL OR height_cm IS NULL OR height_cm <= 0 THEN
        RETURN NULL;
    END IF;
    
    -- 身高从厘米转换为米
    RETURN ROUND(weight_kg / ((height_cm / 100) * (height_cm / 100)), 1);
END;
$$;

COMMENT ON FUNCTION health.calculate_bmi(DECIMAL, DECIMAL) IS '根据体重(kg)和身高(cm)计算BMI';

-- BMI分类函数（你提供的）
CREATE OR REPLACE FUNCTION health.get_bmi_category(bmi_value DECIMAL)
RETURNS VARCHAR(20)
LANGUAGE plpgsql
IMMUTABLE
AS $$
BEGIN
    RETURN CASE 
        WHEN bmi_value IS NULL THEN '未知'
        WHEN bmi_value < 18.5 THEN '偏瘦'
        WHEN bmi_value BETWEEN 18.5 AND 23.9 THEN '正常'
        WHEN bmi_value BETWEEN 24 AND 27.9 THEN '超重'
        WHEN bmi_value BETWEEN 28 AND 31.9 THEN '肥胖'
        WHEN bmi_value >= 32 THEN '严重肥胖'
        ELSE '数据异常'
    END;
END;
$$;

COMMENT ON FUNCTION health.get_bmi_category(DECIMAL) IS '根据BMI值返回健康分类';

-- 获取用户最新BMI信息的函数
CREATE OR REPLACE FUNCTION health.get_user_bmi_info(user_id INT)
RETURNS TABLE (
    bmi_value DECIMAL,
    bmi_category VARCHAR(20),
    last_weight DECIMAL,
    last_weight_date DATE,
    height DECIMAL
)
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    -- 获取用户身高
    SELECT u.height INTO height
    FROM health.users u
    WHERE u.user_id = get_user_bmi_info.user_id;
    
    -- 获取最新体重记录
    SELECT br.weight, br.record_date 
    INTO last_weight, last_weight_date
    FROM health.basic_health_records br
    WHERE br.user_id = get_user_bmi_info.user_id
        AND br.weight IS NOT NULL
    ORDER BY br.record_date DESC
    LIMIT 1;
    
    -- 计算BMI
    IF last_weight IS NOT NULL AND height IS NOT NULL AND height > 0 THEN
        bmi_value := health.calculate_bmi(last_weight, height);
        bmi_category := health.get_bmi_category(bmi_value);
    ELSE
        bmi_value := NULL;
        bmi_category := '未知';
    END IF;
    
    RETURN NEXT;
END;
$$;

COMMENT ON FUNCTION health.get_user_bmi_info(INT) IS '获取用户BMI相关信息';