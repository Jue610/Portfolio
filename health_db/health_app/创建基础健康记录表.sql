-- 基础健康记录表
CREATE TABLE health.basic_health_records (
    record_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES health.users(user_id) ON DELETE CASCADE,
    
    -- 记录时间
    record_date DATE NOT NULL,
    record_time TIME DEFAULT CURRENT_TIME,
    
    -- 身体指标
    weight DECIMAL(5,2) CHECK (weight BETWEEN 20 AND 300),
    height DECIMAL(4,1) CHECK (height BETWEEN 50 AND 250),
    
    -- 计算BMI
    bmi DECIMAL(4,2) GENERATED ALWAYS AS (
        CASE 
            WHEN height > 0 THEN weight / POWER(height/100, 2)
            ELSE NULL
        END
    ) STORED,
    
    -- 血压
    systolic_pressure INTEGER CHECK (systolic_pressure BETWEEN 50 AND 250),
    diastolic_pressure INTEGER CHECK (diastolic_pressure BETWEEN 30 AND 150),
    pulse_pressure INTEGER GENERATED ALWAYS AS (systolic_pressure - diastolic_pressure) STORED,
    
    -- 心率
    heart_rate INTEGER CHECK (heart_rate BETWEEN 30 AND 200),
    
    -- 血糖
    fasting_blood_sugar DECIMAL(4,1) CHECK (fasting_blood_sugar BETWEEN 1.0 AND 30.0),
    
    -- 体温
    body_temperature DECIMAL(4,1) CHECK (body_temperature BETWEEN 35.0 AND 42.0),
    
    -- 睡眠
    sleep_hours DECIMAL(3,1) CHECK (sleep_hours BETWEEN 0 AND 24),
    
    -- 备注
    notes TEXT,
    
    -- 时间戳
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- 约束
    CONSTRAINT unique_user_record_date UNIQUE (user_id, record_date),
    CONSTRAINT valid_blood_pressure CHECK (systolic_pressure > diastolic_pressure)
);

COMMENT ON TABLE health.basic_health_records IS '基础健康指标记录表';
COMMENT ON COLUMN health.basic_health_records.user_id IS '外键，关联用户表，实现数据隔离';
COMMENT ON COLUMN health.basic_health_records.bmi IS '自动计算的BMI值 = 体重(kg) / 身高(m)^2';
COMMENT ON COLUMN health.basic_health_records.pulse_pressure IS '自动计算的脉压差 = 收缩压 - 舒张压';

-- 创建索引
CREATE INDEX idx_bhr_user_date ON health.basic_health_records(user_id, record_date DESC);
CREATE INDEX idx_bhr_weight ON health.basic_health_records(weight);
CREATE INDEX idx_bhr_blood_pressure ON health.basic_health_records(systolic_pressure, diastolic_pressure);