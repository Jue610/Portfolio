# !/usr/bin/env python3
"""
连接到现有 tcm_website 数据库并更新表结构
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from config import config
from extensions import db
from models import *

# 创建应用
app = Flask(__name__)

# 加载配置
app.config.from_object(config['development'])

# 初始化数据库
db.init_app(app)

print("=" * 60)
print("连接到现有 tcm_website 数据库")
print("=" * 60)

with app.app_context():
    try:
        # 1. 测试连接
        db.engine.connect()
        print("✅ 成功连接到现有 MySQL 数据库")

        # 2. 显示数据库信息
        from sqlalchemy import inspect

        inspector = inspect(db.engine)

        # 获取所有表
        existing_tables = inspector.get_table_names()
        print(f"\n📊 现有数据库中的表 ({len(existing_tables)} 个):")
        for table in existing_tables:
            print(f"  - {table}")

        # 3. 检查是否需要创建或更新表
        print("\n🔄 检查表结构...")

        # 获取模型对应的表名
        model_tables = [
            'users', 'medicines', 'acupoints', 'articles',
            'health_checkins', 'favorites',
            'constitution_questions', 'constitution_options',
            'question_dimensions', 'user_constitution_results'
        ]

        missing_tables = []
        for table in model_tables:
            if table not in existing_tables:
                missing_tables.append(table)

        if missing_tables:
            print(f"⚠ 缺少以下表: {', '.join(missing_tables)}")
            print("将创建缺失的表...")

            # 创建所有表（只会创建缺失的表）
            db.create_all()
            print("✅ 已创建缺失的表")
        else:
            print("✅ 所有表都已存在")

            # 检查表结构是否匹配模型
            print("\n🔍 检查表结构匹配...")
            for model in [User, Medicine, Acupoint, Article, HealthCheckin,
                          Favorite, ConstitutionQuestion, ConstitutionOption,
                          QuestionDimension, UserConstitutionResult]:
                table_name = model.__tablename__
                try:
                    # 尝试查询，检查表是否存在且结构基本匹配
                    db.session.query(model).limit(1).all()
                    print(f"  ✅ {table_name}: 表结构匹配")
                except Exception as e:
                    print(f"  ⚠ {table_name}: 表结构不匹配 - {e}")

        # 4. 显示数据统计
        print("\n📈 数据统计:")

        models_to_check = [
            (User, '用户'),
            (Medicine, '中药'),
            (Acupoint, '穴位'),
            (Article, '文章'),
            (ConstitutionQuestion, '体质问题'),
            (ConstitutionOption, '体质选项'),
            (UserConstitutionResult, '体质测试结果')
        ]

        for model, name in models_to_check:
            try:
                count = db.session.query(model).count()
                print(f"  {name}: {count} 条记录")
            except Exception:
                print(f"  {name}: 表不存在或无法查询")

        print("\n" + "=" * 60)
        print("✅ 数据库连接和检查完成")
        print("=" * 60)

        # 5. 询问是否要导入测试数据
        print("\n是否要导入测试数据？(y/n)")
        choice = input().strip().lower()

        if choice == 'y':
            print("\n导入基础数据...")
            from data import main as import_data

            import_data()

            print("\n导入体质测试数据...")
            from add_test_data import add_constitution_data

            add_constitution_data()

            print("\n✅ 数据导入完成！")

        print("\n现在可以启动应用了:")
        print("  python app.py")

    except Exception as e:
        print(f"❌ 数据库操作失败: {str(e)}")
        import traceback

        traceback.print_exc()