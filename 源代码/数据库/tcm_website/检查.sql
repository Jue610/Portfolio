-- 在MySQL中检查
USE tcm_website;

-- 查看问题数量
SELECT COUNT(*) FROM constitution_questions;

-- 查看各维度问题数量
SELECT dimension, COUNT(*) 
FROM question_dimensions 
GROUP BY dimension 
ORDER BY dimension;

-- 查看按性别分类的问题数量
SELECT gender, COUNT(*) 
FROM constitution_questions 
GROUP BY gender;