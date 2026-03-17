-- 创建自动更新updated_at字段的函数
CREATE OR REPLACE FUNCTION health.update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 为用户表创建触发器（注意：openGauss用EXECUTE PROCEDURE）
CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON health.users
    FOR EACH ROW
    EXECUTE PROCEDURE health.update_updated_at_column();

-- 为健康记录表创建触发器
CREATE TRIGGER update_health_records_updated_at
    BEFORE UPDATE ON health.basic_health_records
    FOR EACH ROW
    EXECUTE PROCEDURE health.update_updated_at_column();

-- 为运动记录表创建触发器
CREATE TRIGGER update_exercise_updated_at
    BEFORE UPDATE ON health.exercise_records
    FOR EACH ROW
    EXECUTE PROCEDURE health.update_updated_at_column();

-- 为医疗记录表创建触发器
CREATE TRIGGER update_medical_updated_at
    BEFORE UPDATE ON health.medical_records
    FOR EACH ROW
    EXECUTE PROCEDURE health.update_updated_at_column();