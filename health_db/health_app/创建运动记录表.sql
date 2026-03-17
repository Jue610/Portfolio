-- 运动记录表
CREATE TABLE health.exercise_records (
    exercise_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES health.users(user_id) ON DELETE CASCADE,
    
    -- 运动时间
    exercise_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME,
    
    -- 运动详情
    exercise_type VARCHAR(50) NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
    calories_burned INTEGER CHECK (calories_burned >= 0),
    
    -- 强度
    intensity health.exercise_intensity,
    
    -- 备注
    notes TEXT,
    
    -- 时间戳
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- 约束
    CONSTRAINT valid_time_range CHECK (end_time IS NULL OR end_time > start_time)
);

COMMENT ON TABLE health.exercise_records IS '运动记录表，记录用户运动情况';

-- 创建索引
CREATE INDEX idx_exercise_user_date ON health.exercise_records(user_id, exercise_date DESC);
CREATE INDEX idx_exercise_type ON health.exercise_records(exercise_type);
CREATE INDEX idx_exercise_calories ON health.exercise_records(calories_burned);