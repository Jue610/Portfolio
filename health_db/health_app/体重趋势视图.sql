-- 体重趋势分析视图
CREATE OR REPLACE VIEW health.weight_trend AS
SELECT 
    user_id,
    record_date,
    weight,
    bmi,
    CASE 
        WHEN bmi < 18.5 THEN '偏瘦'
        WHEN bmi BETWEEN 18.5 AND 23.9 THEN '正常'
        WHEN bmi BETWEEN 24 AND 27.9 THEN '超重'
        WHEN bmi >= 28 THEN '肥胖'
        ELSE '未知'
    END AS bmi_category,
    
    -- 计算7天平均
    AVG(weight) OVER (
        PARTITION BY user_id 
        ORDER BY record_date 
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ) AS weight_7d_avg,
    
    -- 计算变化趋势
    weight - LAG(weight) OVER (
        PARTITION BY user_id 
        ORDER BY record_date
    ) AS weight_change
    
FROM health.basic_health_records
WHERE weight IS NOT NULL
ORDER BY user_id, record_date DESC;

COMMENT ON VIEW health.weight_trend IS '体重趋势分析视图，显示体重变化和BMI分类';