#!/usr/bin/env python3
"""
初始化数据库脚本
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import User, Medicine, Acupoint, Article
from werkzeug.security import generate_password_hash


def init_database():
    """初始化数据库"""
    print("正在初始化数据库...")

    with app.app_context():
        try:
            # 创建所有表
            db.create_all()
            print("✓ 数据库表已创建")

            # 检查用户表
            user_count = User.query.count()
            print(f"用户表已有 {user_count} 条记录")

            # 如果用户表为空，创建默认管理员用户
            if user_count == 0:
                admin_user = User(
                    username='admin',
                    password=generate_password_hash('admin123'),
                    email='admin@tcm.com',
                    phone='13888888888',
                    gender='male'
                )
                db.session.add(admin_user)

                # 创建测试用户
                test_users = [
                    {
                        "username": "testuser",
                        "password": generate_password_hash("test123"),
                        "email": "test@example.com",
                        "phone": "13800138000",
                        "gender": "male",
                        "constitution_type": "平和质"
                    },
                    {
                        "username": "zhongyishi",
                        "password": generate_password_hash("doctor123"),
                        "email": "doctor@tcm.com",
                        "phone": "13900139000",
                        "gender": "male",
                        "constitution_type": "气虚质"
                    },
                    {
                        "username": "yangsheng",
                        "password": generate_password_hash("health123"),
                        "email": "health@tcm.com",
                        "phone": "13600136000",
                        "gender": "female",
                        "constitution_type": "阳虚质"
                    }
                ]

                for user_data in test_users:
                    user = User(**user_data)
                    db.session.add(user)

                db.session.commit()
                print("✓ 已创建默认用户")

            # 检查中药数据
            medicine_count = Medicine.query.count()
            print(f"中药表已有 {medicine_count} 条记录")

            # 检查穴位数据
            acupoint_count = Acupoint.query.count()
            print(f"穴位表已有 {acupoint_count} 条记录")

            # 检查文章数据
            article_count = Article.query.count()
            print(f"文章表已有 {article_count} 条记录")

            print("\n✅ 数据库初始化完成")

        except Exception as e:
            print(f"❌ 数据库初始化失败: {str(e)}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    init_database()