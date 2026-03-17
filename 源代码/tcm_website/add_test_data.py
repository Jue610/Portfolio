#!/usr/bin/env python3
"""
体质测试数据导入脚本（修复版）
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from config import config
from extensions import db
from models import ConstitutionQuestion, ConstitutionOption, QuestionDimension

# 创建Flask应用
app = Flask(__name__)
app.config.from_object(config['development'])

# 初始化数据库
db.init_app(app)


def add_constitution_data():
    """导入体质测试数据"""
    print("=" * 60)
    print("体质测试数据导入")
    print("=" * 60)

    with app.app_context():
        try:
            # 1. 首先创建所有表（如果不存在）
            db.create_all()
            print("✓ 数据库表已创建/已存在")

            # 2. 清空现有数据（避免重复）
            print("\n清空现有体质测试数据...")
            try:
                # 注意删除顺序（外键约束）
                QuestionDimension.query.delete()
                ConstitutionOption.query.delete()
                ConstitutionQuestion.query.delete()
                db.session.commit()
                print("✓ 已清空现有数据")
            except Exception as e:
                print(f"使用ORM清空数据时出错: {e}")
                # 使用原生SQL清空
                db.session.execute('SET FOREIGN_KEY_CHECKS = 0')
                db.session.execute('DELETE FROM question_dimensions')
                db.session.execute('DELETE FROM constitution_options')
                db.session.execute('DELETE FROM constitution_questions')
                db.session.execute('SET FOREIGN_KEY_CHECKS = 1')
                db.session.commit()
                print("✓ 已使用SQL清空数据")

            # 3. 插入新的测试数据
            print("\n插入体质测试数据...")

            # 标准中医体质测试问题（约67个）
            questions = [
                # 平和质相关问题
                ("您精力充沛吗？", "common", ["pinghe"]),
                ("您容易疲乏吗？", "common", ["pinghe"]),  # 注意：这个问题也在气虚质中
                ("您说话声音低弱无力吗？", "common", ["pinghe"]),
                ("您感到闷闷不乐、情绪低沉吗？", "common", ["pinghe"]),
                ("您比一般人耐受不了寒冷吗？", "common", ["pinghe"]),
                ("您能适应外界自然和社会环境的变化吗？", "common", ["pinghe"]),
                ("您容易失眠吗？", "common", ["pinghe"]),
                ("您容易忘事（健忘）吗？", "common", ["pinghe"]),

                # 气虚质相关问题
                ("您容易疲乏吗？", "common", ["qixu"]),  # 注意：这个问题也在平和质中
                ("您容易气短（呼吸短促，接不上气）吗？", "common", ["qixu"]),
                ("您容易心慌吗？", "common", ["qixu"]),
                ("您容易头晕或站起时晕眩吗？", "common", ["qixu"]),
                ("您比别人容易患感冒吗？", "common", ["qixu"]),
                ("您喜欢安静、懒得说话吗？", "common", ["qixu"]),
                ("您说话声音低弱无力吗？", "common", ["qixu"]),
                ("您活动量稍大就容易出虚汗吗？", "common", ["qixu"]),

                # 阳虚质相关问题
                ("您手脚发凉吗？", "common", ["yangxu"]),
                ("您胃脘部、背部或腰膝部怕冷吗？", "common", ["yangxu"]),
                ("您感到怕冷、衣服比别人穿得多吗？", "common", ["yangxu"]),
                ("您比一般人耐受不了寒冷吗？", "common", ["yangxu"]),

                # 阴虚质相关问题
                ("您感到手心、脚心发热吗？", "common", ["yinxu"]),
                ("您感觉身体、脸上发热吗？", "common", ["yinxu"]),
                ("您皮肤或口唇干吗？", "common", ["yinxu"]),
                ("您口唇的颜色比一般人红吗？", "common", ["yinxu"]),
                ("您容易便秘或大便干燥吗？", "common", ["yinxu"]),
                ("您面部两颧潮红或偏红吗？", "common", ["yinxu"]),
                ("您感到眼睛干涩吗？", "common", ["yinxu"]),
                ("您感到口干咽燥、总想喝水吗？", "common", ["yinxu"]),

                # 痰湿质相关问题
                ("您感到胸闷或腹部胀满吗？", "common", ["tanshi"]),
                ("您感到身体沉重不轻松或不爽快吗？", "common", ["tanshi"]),
                ("您腹部肥满松软吗？", "common", ["tanshi"]),
                ("您有额部油脂分泌多的现象吗？", "common", ["tanshi"]),
                ("您上眼睑比别人肿吗？", "common", ["tanshi"]),
                ("您嘴里有黏黏的感觉吗？", "common", ["tanshi"]),
                ("您平时痰多，咽喉部总感到有痰堵着吗？", "common", ["tanshi"]),
                ("您舌苔厚腻或有舌苔厚厚的感觉吗？", "common", ["tanshi"]),
                ("您容易困倦吗？", "common", ["tanshi"]),

                # 湿热质相关问题（通用）
                ("您面部或鼻部有油腻感或者油亮发光吗？", "common", ["shire"]),
                ("您易生痤疮或疮疖吗？", "common", ["shire"]),
                ("您感到口苦或嘴里有异味吗？", "common", ["shire"]),
                ("您大便黏滞不爽、有解不尽的感觉吗？", "common", ["shire"]),
                ("您小便时尿道有发热感、尿色浓（深）吗？", "common", ["shire"]),

                # 血瘀质相关问题
                ("您的皮肤在不知不觉中会出现青紫瘀斑吗？", "common", ["xueyu"]),
                ("您两颧部有细微红丝吗？", "common", ["xueyu"]),
                ("您身体上有哪里疼痛吗？", "common", ["xueyu"]),
                ("您面色晦黯或容易出现褐斑吗？", "common", ["xueyu"]),
                ("您容易有黑眼圈吗？", "common", ["xueyu"]),
                ("您容易忘事（健忘）吗？", "common", ["xueyu"]),
                ("您口唇颜色偏黯吗？", "common", ["xueyu"]),

                # 特禀质相关问题
                ("您没有感冒时也会打喷嚏吗？", "common", ["tebing"]),
                ("您没有感冒时也会鼻塞、流鼻涕吗？", "common", ["tebing"]),
                ("您有因季节变化、温度变化或异味等原因而咳嗽的现象吗？", "common", ["tebing"]),
                ("您容易过敏吗？", "common", ["tebing"]),
                ("您的皮肤容易起荨麻疹吗？", "common", ["tebing"]),
                ("您的皮肤因过敏出现过紫癜吗？", "common", ["tebing"]),
                ("您的皮肤一抓就红，并出现抓痕吗？", "common", ["tebing"]),

                # 气郁质相关问题
                ("您感到闷闷不乐、情绪低沉吗？", "common", ["qiyu"]),
                ("您容易精神紧张、焦虑不安吗？", "common", ["qiyu"]),
                ("您多愁善感、感情脆弱吗？", "common", ["qiyu"]),
                ("您容易感到害怕或受到惊吓吗？", "common", ["qiyu"]),
                ("您胁肋部或乳房胀痛吗？", "common", ["qiyu"]),
                ("您无缘无故叹气吗？", "common", ["qiyu"]),
                ("您咽喉部有异物感，且吐之不出、咽之不下吗？", "common", ["qiyu"]),

                # 女性专用问题
                ("您带下色黄（白带颜色发黄）吗？", "female", ["shire"]),

                # 男性专用问题
                ("您有阴囊潮湿吗？", "male", ["shire"]),
                ("您有夜尿频多吗？", "male", ["yangxu"]),
            ]

            print(f"准备插入 {len(questions)} 个问题...")

            question_objects = []

            # 插入问题
            for i, (question_text, gender, dimensions) in enumerate(questions, 1):
                question = ConstitutionQuestion(
                    question=question_text,
                    gender=gender
                )
                db.session.add(question)
                db.session.flush()  # 获取question.id

                question_objects.append((question, dimensions))

                # 显示进度
                if i % 10 == 0:
                    print(f"  已插入 {i} 个问题")

            db.session.commit()
            print(f"✓ 已插入 {len(question_objects)} 个问题")

            # 插入维度关联
            print("\n插入维度关联...")
            dimension_count = 0

            for question, dimensions in question_objects:
                for dimension in dimensions:
                    q_dim = QuestionDimension(
                        question_id=question.id,
                        dimension=dimension,
                        score_weight=1.0
                    )
                    db.session.add(q_dim)
                    dimension_count += 1

            db.session.commit()
            print(f"✓ 已插入 {dimension_count} 个维度关联")

            # 插入选项
            print("\n插入选项...")
            option_count = 0

            for question, dimensions in question_objects:
                # 标准中医体质测试的5级选项
                option_texts = [
                    "没有（根本不）",
                    "很少（有一点）",
                    "有时（有些）",
                    "经常（相当）",
                    "总是（非常）"
                ]

                # 确定计分方式：平和质的问题需要反向计分
                is_pinghe = 'pinghe' in dimensions

                for i, text in enumerate(option_texts):
                    # 计分逻辑
                    if is_pinghe:
                        # 平和质的问题：反向计分（分数越高越好）
                        # 选项：没有(0分)、很少(1分)、有时(2分)、经常(3分)、总是(4分)
                        # 但平和质需要反向：没有(4分)、很少(3分)、有时(2分)、经常(1分)、总是(0分)
                        score = 4 - i
                    else:
                        # 其他体质的问题：正向计分
                        score = i

                    option = ConstitutionOption(
                        question_id=question.id,
                        option_text=text,
                        score=score
                    )
                    db.session.add(option)
                    option_count += 1

            db.session.commit()
            print(f"✓ 已插入 {option_count} 个选项")

            # 4. 显示统计信息
            print("\n" + "=" * 60)
            print("📊 数据统计:")
            print("=" * 60)

            total_questions = ConstitutionQuestion.query.count()
            total_options = ConstitutionOption.query.count()
            total_dimensions = QuestionDimension.query.count()

            print(f"• 问题总数: {total_questions}")
            print(f"• 选项总数: {total_options}")
            print(f"• 维度关联总数: {total_dimensions}")

            # 按维度统计问题数量
            from sqlalchemy import func
            dim_stats = db.session.query(
                QuestionDimension.dimension,
                func.count(QuestionDimension.id).label('count')
            ).group_by(QuestionDimension.dimension).order_by(QuestionDimension.dimension).all()

            print("\n📈 各维度问题数量:")
            dimension_cn = {
                'pinghe': '平和质',
                'qixu': '气虚质',
                'yangxu': '阳虚质',
                'yinxu': '阴虚质',
                'tanshi': '痰湿质',
                'shire': '湿热质',
                'xueyu': '血瘀质',
                'tebing': '特禀质',
                'qiyu': '气郁质'
            }

            for dimension, count in dim_stats:
                cn_name = dimension_cn.get(dimension, dimension)
                print(f"  {cn_name}: {count}题")

            # 按性别统计
            gender_stats = db.session.query(
                ConstitutionQuestion.gender,
                func.count(ConstitutionQuestion.id).label('count')
            ).group_by(ConstitutionQuestion.gender).all()

            print("\n👥 按性别统计:")
            for gender, count in gender_stats:
                gender_cn = {'common': '通用', 'male': '男性', 'female': '女性'}.get(gender, gender)
                print(f"  {gender_cn}: {count}题")

            print("\n✅ 体质测试数据导入完成！")

        except Exception as e:
            print(f"❌ 导入失败: {str(e)}")
            import traceback
            traceback.print_exc()
            db.session.rollback()


if __name__ == "__main__":
    add_constitution_data()