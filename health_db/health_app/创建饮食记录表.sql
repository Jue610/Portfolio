-- 饮食记录表
CREATE TABLE health.diet_records (
    diet_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES health.users(user_id) ON DELETE CASCADE,
    
    -- 饮食时间
    meal_time TIMESTAMP NOT NULL,
    meal_type health.meal_type NOT NULL,
    
    -- 食物信息
    food_name VARCHAR(100) NOT NULL,
    food_category VARCHAR(50),
    quantity DECIMAL(6,2) DEFAULT 1.0,
    unit VARCHAR(20) DEFAULT '份',
    
    -- 营养成分
    calories DECIMAL(6,2) NOT NULL CHECK (calories >= 0),
    protein DECIMAL(5,2) CHECK (protein >= 0),
    carbohydrate DECIMAL(5,2) CHECK (carbohydrate >= 0),
    fat DECIMAL(5,2) CHECK (fat >= 0),
    
    -- 计算字段：总营养成分
    total_calories DECIMAL(8,2) GENERATED ALWAYS AS (calories * quantity) STORED,
    
    -- 备注
    notes TEXT,
    
    -- 时间戳
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- 约束
    CONSTRAINT valid_meal_time CHECK (meal_time <= CURRENT_TIMESTAMP)
);

COMMENT ON TABLE health.diet_records IS '饮食记录表，记录用户每日饮食';
COMMENT ON COLUMN health.diet_records.total_calories IS '自动计算的总热量 = 单位热量 × 数量';

-- 创建索引
CREATE INDEX idx_diet_user_time ON health.diet_records(user_id, meal_time DESC);
CREATE INDEX idx_diet_meal_type ON health.diet_records(meal_type);
CREATE INDEX idx_diet_calories ON health.diet_records(calories);