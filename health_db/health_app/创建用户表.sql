-- 用户信息表
CREATE TABLE health.users (
    user_id SERIAL PRIMARY KEY,
    
    -- 登录信息
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    
    -- 基本信息
    full_name VARCHAR(100) NOT NULL,
    birth_date DATE NOT NULL,
    gender health.gender_type,
    phone_number VARCHAR(20),
    
    -- 身体信息
    height DECIMAL(4,1) CHECK (height BETWEEN 50 AND 250),
    target_weight DECIMAL(5,2),
    
    -- 账户状态
    is_active BOOLEAN DEFAULT TRUE,
    
    -- 时间戳
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login_at TIMESTAMP,
    
    -- 约束
    CONSTRAINT valid_email CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'),
    CONSTRAINT valid_birth_date CHECK (birth_date <= CURRENT_DATE - INTERVAL '1 year')
);

-- 添加表和列注释
COMMENT ON TABLE health.users IS '系统用户信息表，支持多用户登录';
COMMENT ON COLUMN health.users.user_id IS '用户唯一标识符，自增主键';
COMMENT ON COLUMN health.users.username IS '用户名，用于登录，必须唯一';
COMMENT ON COLUMN health.users.password_hash IS '密码哈希值，使用BCrypt加密';
COMMENT ON COLUMN health.users.is_active IS '账户是否激活，TRUE=激活，FALSE=禁用';
COMMENT ON COLUMN health.users.last_login_at IS '最后登录时间，用于会话管理';

-- 立即创建索引
CREATE INDEX idx_users_email ON health.users(email);
CREATE INDEX idx_users_username ON health.users(username);
CREATE INDEX idx_users_active ON health.users(user_id) WHERE is_active = TRUE;