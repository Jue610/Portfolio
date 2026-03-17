
"""
设置系统、数据库和应用的时区
"""

import sys
import os
import pytz
from datetime import datetime

sys.path.append(os.path.dirname(os.path.abspath(__file__)))


def check_current_timezones():
    """检查当前各种时区设置"""
    print("=" * 60)
    print("当前时间检查")
    print("=" * 60)

    # 1. 系统时间
    print("\n1. 系统时间:")
    print(f"   系统时间 (UTC): {datetime.utcnow()}")
    print(f"   系统时间 (本地): {datetime.now()}")

    # 2. 数据库时间（如果可能）
    try:
        from flask import Flask
        from config import config
        from extensions import db

        app = Flask(__name__)
        app.config.from_object(config['development'])
        db.init_app(app)

        with app.app_context():
            # 检查数据库时区
            from sqlalchemy import text
            result = db.session.execute(
                text("SELECT @@global.time_zone, @@session.time_zone, NOW(), UTC_TIMESTAMP()")).fetchone()

            print("\n2. 数据库时间:")
            print(f"   全局时区: {result[0]}")
            print(f"   会话时区: {result[1]}")
            print(f"   数据库当前时间: {result[2]}")
            print(f"   数据库UTC时间: {result[3]}")

    except Exception as e:
        print(f"\n2. 数据库时间: 无法检查 ({e})")

    # 3. Python时区设置
    print("\n3. Python时区设置:")
    try:
        import time
        print(f"   系统时区: {time.tzname}")
        print(f"   时区偏移: {time.timezone / -3600} 小时")

        # 使用pytz检查
        shanghai_tz = pytz.timezone('Asia/Shanghai')
        utc_now = datetime.utcnow().replace(tzinfo=pytz.utc)
        shanghai_now = utc_now.astimezone(shanghai_tz)
        print(f"   北京时间 (通过pytz): {shanghai_now}")

    except Exception as e:
        print(f"   检查失败: {e}")

    print("\n" + "=" * 60)


def set_database_timezone():
    """设置数据库时区"""
    print("\n设置数据库时区...")

    try:
        from flask import Flask
        from config import config
        from extensions import db

        app = Flask(__name__)
        app.config.from_object(config['development'])
        db.init_app(app)

        with app.app_context():
            from sqlalchemy import text

            # 首先检查是否有时区数据
            try:
                # 检查是否有Asia/Shanghai时区
                result = db.session.execute(
                    text("SELECT COUNT(*) FROM mysql.time_zone_name WHERE Name = 'Asia/Shanghai'")
                ).fetchone()

                if result[0] > 0:
                    # 有时区数据，使用名称
                    db.session.execute(text("SET time_zone = 'Asia/Shanghai'"))
                    print("✅ 使用 Asia/Shanghai 时区名称")
                else:
                    # 没有时区数据，使用偏移量
                    db.session.execute(text("SET time_zone = '+08:00'"))
                    print("✅ 使用 +08:00 时区偏移")

                db.session.commit()

                # 验证设置
                result = db.session.execute(text("SELECT @@session.time_zone, NOW()")).fetchone()
                print(f"✅ 数据库时区已设置为: {result[0]}")
                print(f"✅ 数据库当前时间: {result[1]}")

            except Exception as e:
                print(f"❌ 设置数据库时区失败: {e}")

    except Exception as e:
        print(f"❌ 连接数据库失败: {e}")


def main():
    """主函数"""
    print("=" * 60)
    print("时区配置工具")
    print("=" * 60)

    # 1. 检查当前时区
    check_current_timezones()

    # 2. 设置数据库时区
    set_database_timezone()

    # 3. 建议
    print("\n" + "=" * 60)
    print("时区配置建议:")
    print("=" * 60)
    print("1. 最佳实践: 在应用中统一使用 UTC 时间")
    print("2. 只在显示时转换为本地时间")
    print("3. 数据库存储 UTC 时间")
    print("4. 前端根据用户时区显示本地时间")
    print("5. 如果必须在数据库中使用本地时间:")
    print("   a. 设置 MySQL 配置文件 my.cnf")
    print("   b. 或使用连接参数: init_command=SET time_zone='+08:00'")
    print("=" * 60)


if __name__ == "__main__":
    main()