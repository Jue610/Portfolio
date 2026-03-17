"""
检查现有 tcm_website 数据库的结构
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import pymysql


def check_database_structure():
    try:
        # 连接到现有的 tcm_website 数据库
        connection = pymysql.connect(
            host='localhost',
            user='root',  # 修改为你的用户名
            password='123456',  # 修改为你的密码
            database='tcm_website',
            charset='utf8mb4'
        )

        cursor = connection.cursor()

        print("=" * 60)
        print("检查现有 tcm_website 数据库")
        print("=" * 60)

        # 1. 检查数据库信息
        cursor.execute("SELECT DATABASE()")
        db_name = cursor.fetchone()[0]
        print(f"✅ 已连接到数据库: {db_name}")

        # 2. 检查所有表
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()

        print(f"\n📊 数据库中有 {len(tables)} 个表:")
        for table in tables:
            table_name = table[0]
            print(f"\n表名: {table_name}")

            # 检查表结构
            cursor.execute(f"DESCRIBE {table_name}")
            columns = cursor.fetchall()
            print(f"  列数: {len(columns)}")

            # 显示列信息（前5列）
            for i, column in enumerate(columns[:5]):
                col_name, col_type, is_null, key, default, extra = column
                print(f"    {col_name}: {col_type} {'(主键)' if key == 'PRI' else ''}")

            if len(columns) > 5:
                print(f"    ... 还有 {len(columns) - 5} 列")

            # 检查行数
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            row_count = cursor.fetchone()[0]
            print(f"  数据行数: {row_count}")

            # 如果是体质测试相关的表，显示示例数据
            if 'constitution' in table_name.lower() or 'question' in table_name.lower():
                cursor.execute(f"SELECT * FROM {table_name} LIMIT 2")
                sample_rows = cursor.fetchall()
                if sample_rows:
                    print(f"  示例数据 (前2行):")
                    for row in sample_rows:
                        # 只显示前3个字段，避免输出太长
                        print(f"    {row[:3]}...")

        # 3. 检查是否有测试用户
        cursor.execute("SELECT username, email, constitution_type FROM users LIMIT 5")
        users = cursor.fetchall()

        if users:
            print(f"\n👥 用户表中有 {len(users)} 条记录 (显示前5个):")
            for user in users:
                print(f"  用户名: {user[0]}, 邮箱: {user[1]}, 体质: {user[2]}")
        else:
            print("\n👥 用户表中没有记录")

        # 4. 检查是否有体质测试问题
        cursor.execute("SELECT COUNT(*) FROM constitution_questions")
        question_count = cursor.fetchone()[0]
        print(f"\n❓ 体质测试问题数: {question_count}")

        cursor.execute("SELECT COUNT(*) FROM constitution_options")
        option_count = cursor.fetchone()[0]
        print(f"📝 体质测试选项数: {option_count}")

        cursor.close()
        connection.close()

        print("\n" + "=" * 60)
        print("✅ 数据库检查完成")
        print("=" * 60)

        return True

    except pymysql.Error as e:
        print(f"❌ 连接数据库失败: {e}")
        print(f"错误代码: {e.args[0]}")
        print(f"错误信息: {e.args[1]}")

        # 提供具体的解决方案
        if e.args[0] == 1045:
            print("\n🔑 用户名或密码错误")
            print("请修改 config.py 中的用户名和密码")
        elif e.args[0] == 1049:
            print("\n🗄️ 数据库 'tcm_website' 不存在")
            print("请先创建数据库:")
            print("CREATE DATABASE tcm_website CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        elif e.args[0] == 2003:
            print("\n🔌 无法连接到 MySQL 服务器")
            print("请确保 MySQL 服务正在运行")
        else:
            print(f"\n❓ 未知错误，请检查配置")

        return False


if __name__ == "__main__":
    check_database_structure()