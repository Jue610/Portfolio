-- 医疗记录表
CREATE TABLE health.medical_records (
    medical_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES health.users(user_id) ON DELETE CASCADE,
    
    -- 记录信息
    record_date DATE NOT NULL,
    record_type health.medical_record_type NOT NULL,
    
    -- 医疗机构
    hospital_name VARCHAR(100),
    department VARCHAR(50),
    doctor_name VARCHAR(50),
    
    -- 诊断信息
    symptoms TEXT,
    diagnosis TEXT,
    
    -- 治疗信息
    medication_name VARCHAR(100),
    dosage VARCHAR(100),
    
    -- 后续安排
    next_appointment DATE,
    
    -- 备注
    notes TEXT,
    
    -- 时间戳
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- 约束
    CONSTRAINT valid_record_date CHECK (record_date <= CURRENT_DATE)
);

COMMENT ON TABLE health.medical_records IS '医疗记录表，记录用户医疗信息';

-- 创建索引
CREATE INDEX idx_medical_user_date ON health.medical_records(user_id, record_date DESC);
CREATE INDEX idx_medical_record_type ON health.medical_records(record_type);