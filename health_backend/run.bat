@echo off
chcp 65001 > nul
echo ========================================
echo 健康管理系统启动脚本
echo 支持所有新增功能
echo ========================================

REM 检查Python环境
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo ❌ 未找到Python，请先安装Python 3.7+
    pause
    exit /b 1
)

REM 检查依赖
if not exist "requirements.txt" (
    echo ❌ 找不到 requirements.txt
    pause
    exit /b 1
)

REM 检查虚拟环境
if not exist "venv" (
    echo ⚙️ 创建虚拟环境...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo ❌ 创建虚拟环境失败
        pause
        exit /b 1
    )
)

REM 激活虚拟环境
echo ⚙️ 激活虚拟环境...
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo ❌ 激活虚拟环境失败
    pause
    exit /b 1
)

REM 安装依赖
echo ⚙️ 检查依赖包...
python -m pip install --upgrade pip
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo ❌ 安装依赖失败
    pause
    exit /b 1
)

REM 设置环境变量
echo ⚙️ 设置环境变量...
set DATABASE_URL=postgresql://postgres:password@localhost:5432/health_db
set SECRET_KEY=health-system-secret-key-2024
set FLASK_ENV=development

REM 检查数据库连接
echo 🔍 检查数据库连接...
python -c "
import psycopg2
try:
    conn = psycopg2.connect('postgresql://postgres:password@localhost:5432/health_db')
    print('✅ 数据库连接成功')

    # 检查新增功能表是否存在
    with conn.cursor() as cur:
        cur.execute(\"SELECT EXISTS(SELECT 1 FROM information_schema.tables WHERE table_schema='health' AND table_name='food_database')\")
        if cur.fetchone()[0]:
            print('✅ 饮食功能表已存在')

        cur.execute(\"SELECT EXISTS(SELECT 1 FROM information_schema.tables WHERE table_schema='health' AND table_name='exercise_types')\")
        if cur.fetchone()[0]:
            print('✅ 运动功能表已存在')

        cur.execute(\"SELECT EXISTS(SELECT 1 FROM information_schema.tables WHERE table_schema='health' AND table_name='medication_database')\")
        if cur.fetchone()[0]:
            print('✅ 医疗功能表已存在')

        cur.execute(\"SELECT EXISTS(SELECT 1 FROM information_schema.tables WHERE table_schema='health' AND table_name='health_reports')\")
        if cur.fetchone()[0]:
            print('✅ 报告功能表已存在')

    conn.close()
except Exception as e:
    print(f'❌ 数据库连接失败: {e}')
    exit(1)
"

if %errorlevel% neq 0 (
    echo ❌ 数据库检查失败
    echo 请确保:
    echo 1. PostgreSQL/OpenGauss 正在运行
    echo 2. 数据库 health_db 已创建
    echo 3. 用户名密码正确
    pause
    exit /b 1
)

REM 启动服务
echo ========================================
echo 🚀 启动健康管理系统后端服务...
echo 📊 已支持功能:
echo   1. 用户认证和管理
echo   2. 饮食功能增强
echo   3. 运动功能增强
echo   4. 医疗功能增强
echo   5. 健康报告生成
echo   6. 数据可视化
echo   7. 数据查询统计
echo ========================================
echo 🌐 服务地址: http://localhost:5000
echo 📚 API测试: http://localhost:5000/api/health
echo 📧 技术支持: 按 Ctrl+C 停止服务
echo ========================================

python server.py

REM 如果服务停止，保持窗口打开
echo.
echo 服务已停止
pause