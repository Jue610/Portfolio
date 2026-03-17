-- 1. 性别枚举
CREATE TYPE health.gender_type AS ENUM ('M', 'F', 'O');
COMMENT ON TYPE health.gender_type IS '性别：M-男性, F-女性, O-其他';

-- 2. 餐食类型枚举
CREATE TYPE health.meal_type AS ENUM ('早餐', '午餐', '晚餐', '加餐');
COMMENT ON TYPE health.meal_type IS '餐食类型';

-- 3. 运动强度枚举
CREATE TYPE health.exercise_intensity AS ENUM ('低', '中', '高');
COMMENT ON TYPE health.exercise_intensity IS '运动强度';

-- 4. 医疗记录类型枚举
CREATE TYPE health.medical_record_type AS ENUM ('就诊', '检查', '用药', '手术', '体检');
COMMENT ON TYPE health.medical_record_type IS '医疗记录类型';

-- 5. 验证类型创建
SELECT typname, typcategory 
FROM pg_type 
WHERE typnamespace = (SELECT oid FROM pg_namespace WHERE nspname = 'health');