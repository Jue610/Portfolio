-- 角色表
CREATE TABLE health.roles (
    role_id SERIAL PRIMARY KEY,
    role_name VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 用户角色关联表
CREATE TABLE health.user_roles (
    user_id INTEGER NOT NULL REFERENCES health.users(user_id) ON DELETE CASCADE,
    role_id INTEGER NOT NULL REFERENCES health.roles(role_id) ON DELETE CASCADE,
    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, role_id)
);

-- 插入默认角色
INSERT INTO health.roles (role_name, description) VALUES 
    ('USER', '普通用户'),
    ('PREMIUM_USER', '高级用户'),
    ('ADMIN', '系统管理员');

-- 创建索引
CREATE INDEX idx_user_roles_user ON health.user_roles(user_id);
CREATE INDEX idx_user_roles_role ON health.user_roles(role_id);

COMMENT ON TABLE health.roles IS '角色定义表';
COMMENT ON TABLE health.user_roles IS '用户角色关联表';