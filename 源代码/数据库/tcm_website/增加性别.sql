-- 首先，连接到您的数据库
USE tcm_website;

-- 为体质问题表添加性别字段
ALTER TABLE constitution_questions 
ADD COLUMN gender VARCHAR(10) DEFAULT 'common' COMMENT '题目适用性别: common-通用, male-仅男, female-仅女';

-- 可选：为用户表添加性别字段（如果您想在用户注册时记录性别）
ALTER TABLE users 
ADD COLUMN gender VARCHAR(10) DEFAULT 'unknown' COMMENT '用户性别: male-男, female-女, unknown-未知';

-- 可选：为用户体质结果表添加英文标识字段
ALTER TABLE user_constitution_results 
ADD COLUMN constitution_type_en VARCHAR(50) COMMENT '体质类型英文标识';

-- 查看表结构确认修改成功
DESCRIBE constitution_questions;