
"""
快速修复数据库
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from config import config
from extensions import db
from models import *

app = Flask(__name__)
app.config.from_object(config['development'])
db.init_app(app)

with app.app_context():
    print("正在重建数据库表...")
    try:
        # 删除所有表
        db.drop_all()
        print("✓ 已删除所有表")

        # 重新创建所有表
        db.create_all()
        print("✓ 已重新创建所有表")

        print("\n✅ 数据库重建完成！")
        print("\n现在可以运行：")
        print("1. python data.py          # 导入基础数据")
        print("2. python add_test_data.py # 导入体质测试数据")
        print("3. python app.py           # 启动应用")

    except Exception as e:
        print(f"❌ 错误: {str(e)}")
        import traceback

        traceback.print_exc()