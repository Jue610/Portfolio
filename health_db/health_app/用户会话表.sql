-- 用户会话表（支持多设备同时登录）
-- 1. 创建用户会话表（使用BIGSERIAL方案，避免UUID兼容性问题）
DO $$
BEGIN
    -- 创建新的用户会话表
    CREATE TABLE health.user_sessions (
        session_id BIGSERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES health.users(user_id) ON DELETE CASCADE,
        
        -- 会话令牌（JWT格式，用于API认证）
        session_token VARCHAR(512) UNIQUE NOT NULL,
        token_type VARCHAR(20) DEFAULT 'Bearer',
        
        -- 设备信息
        device_type VARCHAR(20) DEFAULT 'web',
        device_name VARCHAR(100),
        device_id VARCHAR(100),
        device_os VARCHAR(50),
        device_brand VARCHAR(50),
        
        -- 网络信息
        ip_address VARCHAR(45),
        user_agent TEXT,
        location VARCHAR(100),
        
        -- 时间信息
        login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        expires_at TIMESTAMP NOT NULL,
        
        -- 状态信息
        is_active BOOLEAN DEFAULT TRUE,
        logout_time TIMESTAMP,
        logout_reason VARCHAR(50),
        
        -- 安全信息
        is_secure BOOLEAN DEFAULT TRUE,  -- 是否HTTPS
        login_method VARCHAR(20) DEFAULT 'password',  -- 登录方式
        
        -- 时间戳
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        
        -- 约束
        CONSTRAINT chk_device_type CHECK (device_type IN ('web', 'android', 'ios', 'windows', 'macos', 'linux', 'other')),
        CONSTRAINT chk_token_type CHECK (token_type IN ('Bearer', 'Basic', 'ApiKey')),
        CONSTRAINT chk_login_method CHECK (login_method IN ('password', 'wechat', 'phone', 'email', 'other')),
        CONSTRAINT valid_expiry CHECK (expires_at > login_time),
        CONSTRAINT valid_ip CHECK (ip_address ~ '^(\d{1,3}\.){3}\d{1,3}$' OR ip_address ~ '^([0-9a-fA-F:]+)$')
    );
    
    RAISE NOTICE '用户会话表创建成功';
    
EXCEPTION WHEN OTHERS THEN
    RAISE EXCEPTION '创建表失败: %', SQLERRM;
END $$;

-- 2. 创建索引
DO $$
BEGIN
    -- 用户ID索引（快速查找用户的所有会话）
    CREATE INDEX idx_sessions_user ON health.user_sessions(user_id);
    RAISE NOTICE '✅ 用户ID索引创建成功';
    
    -- 会话令牌索引（唯一，快速验证令牌）
    CREATE UNIQUE INDEX idx_sessions_token ON health.user_sessions(session_token);
    RAISE NOTICE '✅ 会话令牌索引创建成功';
    
    -- 活跃会话索引（只索引活跃会话）
    CREATE INDEX idx_sessions_active ON health.user_sessions(user_id, expires_at) 
    WHERE is_active = TRUE;
    RAISE NOTICE '✅ 活跃会话索引创建成功';
    
    -- 设备索引（按设备查找）
    CREATE INDEX idx_sessions_device ON health.user_sessions(device_id) 
    WHERE device_id IS NOT NULL;
    RAISE NOTICE '✅ 设备索引创建成功';
    
    -- 过期时间索引（用于定时清理）
    CREATE INDEX idx_sessions_expiry ON health.user_sessions(expires_at) 
    WHERE is_active = TRUE;
    RAISE NOTICE '✅ 过期时间索引创建成功';
    
    -- 复合索引：用户+设备（检查同一设备是否已登录）
    CREATE INDEX idx_sessions_user_device ON health.user_sessions(user_id, device_type, device_id);
    RAISE NOTICE '✅ 用户设备复合索引创建成功';
    
    -- 时间范围查询索引
    CREATE INDEX idx_sessions_time_range ON health.user_sessions(login_time, last_activity);
    RAISE NOTICE '✅ 时间范围索引创建成功';
    
EXCEPTION WHEN OTHERS THEN
    RAISE EXCEPTION '创建索引失败: %', SQLERRM;
END $$;

-- 3. 添加表和列注释
COMMENT ON TABLE health.user_sessions IS '用户会话管理表，支持多设备同时登录，记录用户的登录状态和设备信息';

COMMENT ON COLUMN health.user_sessions.session_id IS '会话唯一标识符（自增主键）';
COMMENT ON COLUMN health.user_sessions.user_id IS '用户ID，关联users表';
COMMENT ON COLUMN health.user_sessions.session_token IS 'JWT令牌或其他认证令牌，用于API请求验证';
COMMENT ON COLUMN health.user_sessions.device_type IS '设备类型：web/安卓/iOS/Windows/macOS/Linux/其他';
COMMENT ON COLUMN health.user_sessions.device_id IS '设备唯一标识符（如Android ID、iOS UDID、浏览器指纹等）';
COMMENT ON COLUMN health.user_sessions.ip_address IS '登录IP地址';
COMMENT ON COLUMN health.user_sessions.login_time IS '登录时间';
COMMENT ON COLUMN health.user_sessions.last_activity IS '最后活动时间，用于会话超时判断';
COMMENT ON COLUMN health.user_sessions.expires_at IS '会话过期时间，基于令牌有效期设置';
COMMENT ON COLUMN health.user_sessions.is_active IS '会话状态：TRUE=活跃有效，FALSE=已登出或过期';
COMMENT ON COLUMN health.user_sessions.logout_reason IS '登出原因：用户主动登出/过期自动登出/管理员强制登出等';

-- 4. 创建自动更新时间的触发器函数
CREATE OR REPLACE FUNCTION health.update_user_sessions_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    
    -- 如果是更新操作且会话仍然活跃，更新最后活动时间
    IF TG_OP = 'UPDATE' AND NEW.is_active = TRUE AND OLD.is_active = TRUE THEN
        NEW.last_activity = CURRENT_TIMESTAMP;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 5. 创建触发器
DO $$
BEGIN
    DROP TRIGGER IF EXISTS trg_update_user_sessions ON health.user_sessions;
    
    CREATE TRIGGER trg_update_user_sessions
        BEFORE UPDATE ON health.user_sessions
        FOR EACH ROW
        EXECUTE PROCEDURE health.update_user_sessions_timestamp();
    
    RAISE NOTICE '自动更新时间触发器创建成功';
END $$;

-- 会话管理函数（使用FUNCTION而不是PROCEDURE）
-- 6. 创建用户会话函数
DO $$
BEGIN

    DROP FUNCTION IF EXISTS health.create_user_session(
        INTEGER, VARCHAR, VARCHAR, VARCHAR, 
        VARCHAR, VARCHAR, TEXT, INTEGER
    );
    
    RAISE NOTICE '准备创建用户会话函数...';
END $$;

CREATE OR REPLACE FUNCTION health.create_user_session(
    p_user_id INTEGER,
    p_session_token VARCHAR,
    p_device_type VARCHAR DEFAULT 'web',
    p_device_id VARCHAR DEFAULT NULL,
    p_device_name VARCHAR DEFAULT NULL,
    p_ip_address VARCHAR DEFAULT NULL,
    p_user_agent TEXT DEFAULT NULL,
    p_expires_in_hours INTEGER DEFAULT 24,
    p_login_method VARCHAR DEFAULT 'password'
)
RETURNS BIGINT
LANGUAGE plpgsql
AS $$
DECLARE
    v_expires_at TIMESTAMP;
    v_session_id BIGINT;
    v_existing_sessions INTEGER;
BEGIN
    -- 计算过期时间
    v_expires_at := CURRENT_TIMESTAMP + (p_expires_in_hours || ' hours')::INTERVAL;
    
    -- 检查同一设备是否已有活跃会话
    SELECT COUNT(*) INTO v_existing_sessions
    FROM health.user_sessions
    WHERE user_id = p_user_id
      AND device_id = p_device_id
      AND is_active = TRUE
      AND expires_at > CURRENT_TIMESTAMP;
    
    -- 如果同一设备已有活跃会话，先登出旧的
    IF v_existing_sessions > 0 THEN
        UPDATE health.user_sessions 
        SET is_active = FALSE,
            logout_time = CURRENT_TIMESTAMP,
            logout_reason = '新设备登录，自动登出旧会话',
            updated_at = CURRENT_TIMESTAMP
        WHERE user_id = p_user_id
          AND device_id = p_device_id
          AND is_active = TRUE;
    END IF;
    
    -- 插入新会话
    INSERT INTO health.user_sessions (
        user_id, session_token, device_type, device_id, 
        device_name, ip_address, user_agent, expires_at,
        login_method, device_brand
    ) VALUES (
        p_user_id, p_session_token, p_device_type, p_device_id,
        p_device_name, p_ip_address, p_user_agent, v_expires_at,
        p_login_method,
        CASE 
            WHEN p_user_agent ILIKE '%iphone%' OR p_user_agent ILIKE '%ipad%' THEN 'Apple'
            WHEN p_user_agent ILIKE '%android%' THEN 'Android'
            WHEN p_user_agent ILIKE '%windows%' THEN 'Microsoft'
            WHEN p_user_agent ILIKE '%mac%' THEN 'Apple'
            WHEN p_user_agent ILIKE '%linux%' THEN 'Linux'
            ELSE 'Unknown'
        END
    ) RETURNING session_id INTO v_session_id;
    
    -- 更新用户的最后登录时间
    UPDATE health.users 
    SET last_login_at = CURRENT_TIMESTAMP,
        updated_at = CURRENT_TIMESTAMP
    WHERE user_id = p_user_id;
    
    RAISE NOTICE '用户 % 登录成功，会话ID: %，设备: %', p_user_id, v_session_id, p_device_type;
    
    RETURN v_session_id;
END;
$$;

COMMENT ON FUNCTION health.create_user_session(INTEGER, VARCHAR, VARCHAR, VARCHAR, VARCHAR, VARCHAR, TEXT, INTEGER, VARCHAR) 
IS '创建用户会话，支持多设备登录，返回会话ID';

-- 7. 用户登出函数
DROP FUNCTION IF EXISTS health.logout_user_session(VARCHAR, VARCHAR);
CREATE OR REPLACE FUNCTION health.logout_user_session(
    p_session_token VARCHAR,
    p_logout_reason VARCHAR DEFAULT '用户主动登出'
)
RETURNS BOOLEAN
LANGUAGE plpgsql
AS $$
DECLARE
    v_user_id INTEGER;
    v_updated BOOLEAN := FALSE;
BEGIN
    -- 更新会话状态
    UPDATE health.user_sessions 
    SET is_active = FALSE,
        logout_time = CURRENT_TIMESTAMP,
        logout_reason = p_logout_reason,
        updated_at = CURRENT_TIMESTAMP
    WHERE session_token = p_session_token
      AND is_active = TRUE
    RETURNING user_id INTO v_user_id;
    
    IF v_user_id IS NOT NULL THEN
        v_updated := TRUE;
        RAISE NOTICE '用户 % 已登出，原因: %', v_user_id, p_logout_reason;
    END IF;
    
    RETURN v_updated;
END;
$$;

COMMENT ON FUNCTION health.logout_user_session(VARCHAR, VARCHAR) 
IS '用户登出，返回是否成功';

-- 8. 清理过期会话函数
DROP FUNCTION IF EXISTS health.cleanup_expired_sessions();
CREATE OR REPLACE FUNCTION health.cleanup_expired_sessions()
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_cleaned_count INTEGER;
BEGIN
    -- 标记过期会话为不活跃
    UPDATE health.user_sessions 
    SET is_active = FALSE, 
        logout_time = CURRENT_TIMESTAMP,
        logout_reason = '过期自动登出',
        updated_at = CURRENT_TIMESTAMP
    WHERE is_active = TRUE 
      AND expires_at < CURRENT_TIMESTAMP;
    
    GET DIAGNOSTICS v_cleaned_count = ROW_COUNT;
    
    RAISE NOTICE '清理了 % 个过期会话', v_cleaned_count;
    
    RETURN v_cleaned_count;
END;
$$;

COMMENT ON FUNCTION health.cleanup_expired_sessions() 
IS '清理过期会话，返回清理的数量';

-- 9. 获取用户活跃会话函数
DROP FUNCTION IF EXISTS health.get_user_active_sessions(INTEGER);
CREATE OR REPLACE FUNCTION health.get_user_active_sessions(
    p_user_id INTEGER
)
RETURNS TABLE (
    session_id BIGINT,
    session_token VARCHAR,
    device_type VARCHAR,
    device_name VARCHAR,
    device_brand VARCHAR,
    login_time TIMESTAMP,
    last_activity TIMESTAMP,
    expires_at TIMESTAMP,
    ip_address VARCHAR,
    login_method VARCHAR,
    remaining_minutes INTEGER,
    is_secure BOOLEAN
)
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    RETURN QUERY
    SELECT 
        us.session_id,
        us.session_token,
        us.device_type,
        us.device_name,
        us.device_brand,
        us.login_time,
        us.last_activity,
        us.expires_at,
        us.ip_address,
        us.login_method,
        EXTRACT(EPOCH FROM (us.expires_at - CURRENT_TIMESTAMP)) / 60::INTEGER as remaining_minutes,
        us.is_secure
    FROM health.user_sessions us
    WHERE us.user_id = p_user_id
      AND us.is_active = TRUE
      AND us.expires_at > CURRENT_TIMESTAMP
    ORDER BY us.login_time DESC;
END;
$$;

COMMENT ON FUNCTION health.get_user_active_sessions(INTEGER) 
IS '获取用户所有活跃会话的详细信息';

-- 10. 强制登出用户所有设备函数
DROP FUNCTION IF EXISTS health.force_logout_all_devices(INTEGER, VARCHAR);
CREATE OR REPLACE FUNCTION health.force_logout_all_devices(
    p_user_id INTEGER,
    p_reason VARCHAR DEFAULT '管理员强制登出'
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_logged_out_count INTEGER;
BEGIN
    -- 登出用户所有活跃会话
    UPDATE health.user_sessions 
    SET is_active = FALSE,
        logout_time = CURRENT_TIMESTAMP,
        logout_reason = p_reason,
        updated_at = CURRENT_TIMESTAMP
    WHERE user_id = p_user_id
      AND is_active = TRUE;
    
    GET DIAGNOSTICS v_logged_out_count = ROW_COUNT;
    
    RAISE NOTICE '用户 % 的所有设备已登出，共 % 个会话，原因: %', 
        p_user_id, v_logged_out_count, p_reason;
    
    RETURN v_logged_out_count;
END;
$$;

COMMENT ON FUNCTION health.force_logout_all_devices(INTEGER, VARCHAR) 
IS '强制登出用户所有设备的会话，返回登出的会话数量';

-- 11. 会话验证函数
DROP FUNCTION IF EXISTS health.validate_session_token(VARCHAR);
CREATE OR REPLACE FUNCTION health.validate_session_token(
    p_session_token VARCHAR
)
RETURNS TABLE (
    is_valid BOOLEAN,
    user_id INTEGER,
    session_id BIGINT,
    device_type VARCHAR,
    expires_at TIMESTAMP,
    remaining_seconds INTEGER
)
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    RETURN QUERY
    SELECT 
        TRUE as is_valid,
        us.user_id,
        us.session_id,
        us.device_type,
        us.expires_at,
        EXTRACT(EPOCH FROM (us.expires_at - CURRENT_TIMESTAMP))::INTEGER as remaining_seconds
    FROM health.user_sessions us
    WHERE us.session_token = p_session_token
      AND us.is_active = TRUE
      AND us.expires_at > CURRENT_TIMESTAMP
    LIMIT 1;
    
    -- 如果没有找到有效会话，返回默认值
    IF NOT FOUND THEN
        RETURN QUERY SELECT FALSE, NULL::INTEGER, NULL::BIGINT, NULL::VARCHAR, NULL::TIMESTAMP, 0;
    END IF;
END;
$$;

COMMENT ON FUNCTION health.validate_session_token(VARCHAR) 
IS '验证会话令牌是否有效，返回验证结果和会话信息';