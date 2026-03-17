#!/usr/bin/env python3
"""
修复数据库表结构脚本
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from config import config
from extensions import db

# 创建Flask应用
app = Flask(__name__)
app.config.from_object(config['development'])

# 初始化数据库
db.init_app(app)


def fix_database_structure():
    """修复数据库表结构"""
    print("=" * 60)
    print("修复数据库表结构")
    print("=" * 60)

    with app.app_context():
        try:
            # 1. 检查现有表结构
            print("检查现有表结构...")

            # 检查 constitution_questions 表结构
            result = db.session.execute("""
                SHOW COLUMNS FROM constitution_questions
            """)
            columns = [row[0] for row in result]
            print(f"constitution_questions 表的列: {columns}")

            # 2. 如果需要，修改表结构
            if 'question_type' in columns:
                print("移除 question_type 列...")
                db.session.execute("""
                    ALTER TABLE constitution_questions 
                    DROP COLUMN question_type
                """)
                print("✓ 已移除 question_type 列")

            # 3. 重新创建表（如果表结构有问题）
            print("\n重新创建表（如果需要）...")
            db.create_all()
            print("✓ 表结构已更新")

            # 4. 检查体质测试相关表
            print("\n检查体质测试相关表:")

            tables_to_check = [
                'constitution_questions',
                'constitution_options',
                'question_dimensions'
            ]

            for table in tables_to_check:
                try:
                    count = db.session.execute(f"SELECT COUNT(*) FROM {table}").scalar()
                    print(f"  {table}: {count} 行记录")
                except Exception as e:
                    print(f"  {table}: 不存在或错误 - {e}")

            print("\n✅ 数据库表结构修复完成")

        except Exception as e:
            print(f"❌ 修复失败: {str(e)}")
            import traceback
            traceback.print_exc()
            db.session.rollback()


if __name__ == "__main__":
    fix_database_structure()