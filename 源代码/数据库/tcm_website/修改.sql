-- 1. 确保数据库存在
CREATE DATABASE IF NOT EXISTS tcm_website CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE tcm_website;

-- 2. 用户表 - 修正，移除重复字段
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20),
    avatar VARCHAR(255),
    constitution_type VARCHAR(50),
    reset_token VARCHAR(100),
    reset_token_expires TIMESTAMP NULL,
    gender VARCHAR(10) DEFAULT 'unknown',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 3. 中药百科表
CREATE TABLE IF NOT EXISTS medicines (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    pinyin VARCHAR(100),
    alias TEXT,
    category VARCHAR(50),
    taste VARCHAR(100),
    meridian_tropism VARCHAR(100),
    efficacy TEXT NOT NULL,
    usage_dosage TEXT,
    contraindications TEXT,
    modern_research TEXT,
    image_url VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. 穴位百科表
CREATE TABLE IF NOT EXISTS acupoints (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    pinyin VARCHAR(100),
    code VARCHAR(20),
    location TEXT NOT NULL,
    indications TEXT NOT NULL,
    manipulation TEXT,
    precautions TEXT,
    image_url VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. 文章表
CREATE TABLE IF NOT EXISTS articles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    content TEXT NOT NULL,
    author VARCHAR(100),
    category ENUM('expert', 'seasonal', 'knowledge') NOT NULL,
    season VARCHAR(20),
    tags VARCHAR(255),
    view_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 6. 体质测试问题表
CREATE TABLE IF NOT EXISTS constitution_questions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    question TEXT NOT NULL,
    dimension VARCHAR(50),
    gender VARCHAR(10) DEFAULT 'common',
    weight DECIMAL(3,2) DEFAULT 1.0
);

-- 7. 体质测试选项表
CREATE TABLE IF NOT EXISTS constitution_options (
    id INT AUTO_INCREMENT PRIMARY KEY,
    question_id INT NOT NULL,
    option_text VARCHAR(255) NOT NULL,
    score INT NOT NULL,
    dimension VARCHAR(50),
    FOREIGN KEY (question_id) REFERENCES constitution_questions(id) ON DELETE CASCADE
);

-- 8. 用户体质测试结果表
CREATE TABLE IF NOT EXISTS user_constitution_results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    test_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    yangxu_score INT DEFAULT 0,
    yinxu_score INT DEFAULT 0,
    qixu_score INT DEFAULT 0,
    tanshi_score INT DEFAULT 0,
    shire_score INT DEFAULT 0,
    xueyu_score INT DEFAULT 0,
    tebing_score INT DEFAULT 0,
    qiyu_score INT DEFAULT 0,
    pinghe_score INT DEFAULT 0,
    constitution_type VARCHAR(50),
    constitution_type_en VARCHAR(50),
    advice TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 9. 养生打卡记录表
CREATE TABLE IF NOT EXISTS health_checkins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    checkin_date DATE NOT NULL,
    sleep_quality ENUM('poor', 'fair', 'good', 'excellent'),
    mood ENUM('poor', 'fair', 'good', 'excellent'),
    energy_level ENUM('low', 'medium', 'high'),
    exercise_minutes INT,
    water_intake_ml INT,
    tcm_practice VARCHAR(255),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_checkin (user_id, checkin_date),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 10. 收藏表
CREATE TABLE IF NOT EXISTS favorites (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    item_type ENUM('medicine', 'acupoint', 'article') NOT NULL,
    item_id INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);