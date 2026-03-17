-- 创建数据库
CREATE DATABASE IF NOT EXISTS tcm_website CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE tcm_website;

-- 用户表
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20),
    avatar VARCHAR(255),
    constitution_type VARCHAR(50), -- 体质类型
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 中药百科表
CREATE TABLE medicines (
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

-- 穴位百科表
CREATE TABLE acupoints (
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

-- 文章表 (专家文章和四季养生)
CREATE TABLE articles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    content TEXT NOT NULL,
    author VARCHAR(100),
    category ENUM('expert', 'seasonal', 'knowledge') NOT NULL,
    season VARCHAR(20), -- 针对四季养生
    tags VARCHAR(255),
    view_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 体质测试问题表
CREATE TABLE constitution_questions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    question TEXT NOT NULL,
    dimension VARCHAR(50), -- 所属维度：阳虚、阴虚等
    weight DECIMAL(3,2) DEFAULT 1.0
);

-- 体质测试选项表
CREATE TABLE constitution_options (
    id INT AUTO_INCREMENT PRIMARY KEY,
    question_id INT NOT NULL,
    option_text VARCHAR(255) NOT NULL,
    score INT NOT NULL, -- 选项对应的分数
    dimension VARCHAR(50), -- 影响哪个体质维度
    FOREIGN KEY (question_id) REFERENCES constitution_questions(id) ON DELETE CASCADE
);

-- 用户体质测试结果表
CREATE TABLE user_constitution_results (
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
    advice TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 养生打卡记录表
CREATE TABLE health_checkins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    checkin_date DATE NOT NULL,
    sleep_quality ENUM('poor', 'fair', 'good', 'excellent'),
    mood ENUM('poor', 'fair', 'good', 'excellent'),
    energy_level ENUM('low', 'medium', 'high'),
    exercise_minutes INT,
    water_intake_ml INT,
    tcm_practice VARCHAR(255), -- 中医养生实践，如艾灸、按摩等
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_checkin (user_id, checkin_date),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 收藏表
CREATE TABLE favorites (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    item_type ENUM('medicine', 'acupoint', 'article') NOT NULL,
    item_id INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 插入示例数据
-- 插入中药示例数据
INSERT INTO medicines (name, pinyin, category, taste, meridian_tropism, efficacy, usage_dosage) VALUES
('人参', 'Renshen', '补虚药', '甘、微苦，平', '脾、肺、心经', '大补元气，复脉固脱，补脾益肺，生津养血，安神益智', '3-9g，另煎兑服；也可研粉吞服，一次2g，一日2次'),
('枸杞子', 'Gouqizi', '补虚药', '甘，平', '肝、肾经', '滋补肝肾，益精明目', '6-12g，煎服'),
('当归', 'Danggui', '补血药', '甘、辛，温', '肝、心、脾经', '补血活血，调经止痛，润肠通便', '6-12g，煎服');

-- 插入穴位示例数据
INSERT INTO acupoints (name, pinyin, code, location, indications) VALUES
('足三里', 'Zusanli', 'ST36', '小腿外侧，犊鼻下3寸，胫骨前嵴外1横指处', '胃痛、呕吐、腹胀、肠鸣、消化不良、泄泻、便秘、痢疾、虚劳羸瘦'),
('合谷', 'Hegu', 'LI4', '手背，第1、2掌骨间，当第二掌骨桡侧的中点处', '头痛、目赤肿痛、鼻衄、齿痛、口眼歪斜、耳聋、咽喉肿痛、发热、无汗、多汗'),
('关元', 'Guanyuan', 'CV4', '下腹部，前正中线上，脐中下3寸', '中风脱证、虚劳冷惫、羸瘦无力、少腹疼痛、腹泻、痢疾、脱肛、遗精、阳痿、早泄');

-- 插入文章示例数据
INSERT INTO articles (title, content, author, category, season, tags) VALUES
('春季养肝正当时', '春季是万物复苏的季节，中医认为春季对应肝脏，此时养肝最为适宜...', '张仲景', 'seasonal', 'spring', '春季,养肝,养生'),
('中医如何调理亚健康', '现代人生活节奏快，压力大，常常处于亚健康状态。中医通过辨证论治...', '李时珍', 'expert', NULL, '亚健康,调理,中医'),
('秋季润燥食疗方', '秋季干燥，易伤肺阴。推荐几种润燥食疗方：银耳莲子羹、百合粥...', '王清任', 'seasonal', 'autumn', '秋季,润燥,食疗');

-- 插入体质测试问题
INSERT INTO constitution_questions (question, dimension) VALUES
('您手脚发凉吗？', 'yangxu'),
('您胃脘部、背部或腰膝部怕冷吗？', 'yangxu'),
('您感到怕冷、衣服比别人穿得多吗？', 'yangxu'),
('您容易疲乏吗？', 'qixu'),
('您容易气短（呼吸短促，接不上气）吗？', 'qixu'),
('您容易心慌吗？', 'qixu'),
('您容易头晕或站起时晕眩吗？', 'qixu');