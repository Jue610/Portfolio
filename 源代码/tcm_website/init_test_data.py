#!/usr/bin/env python3
"""
初始化中医科普网站数据库数据
包括体质测试问题
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import ConstitutionQuestion, ConstitutionOption
from datetime import datetime


def init_constitution_test_data():
    """初始化体质测试数据"""
    print("开始初始化体质测试数据...")

    try:
        # 清空现有数据
        ConstitutionOption.query.delete()
        ConstitutionQuestion.query.delete()
        db.session.commit()
        print("已清空现有测试数据")
    except Exception as e:
        print(f"清空数据时出错: {e}")
        db.session.rollback()

    # 定义所有问题（根据性别区分）
    questions_data = [
        # 平和质问题 (8个，通用)
        ("您精力充沛吗？", "pinghe", "common", 1.0),
        ("您容易疲乏吗？*", "pinghe", "common", 1.0),
        ("您说话声音低弱无力吗？*", "pinghe", "common", 1.0),
        ("您感到闷闷不乐、情绪低沉吗？*", "pinghe", "common", 1.0),
        ("您比一般人耐受不了寒冷吗？*", "pinghe", "common", 1.0),
        ("您能适应外界自然和社会环境的变化吗？", "pinghe", "common", 1.0),
        ("您容易失眠吗？*", "pinghe", "common", 1.0),
        ("您容易忘事（健忘）吗？*", "pinghe", "common", 1.0),

        # 气虚质问题 (8个，通用)
        ("您容易疲乏吗？", "qixu", "common", 1.0),
        ("您容易气短（呼吸短促，接不上气）吗？", "qixu", "common", 1.0),
        ("您容易心慌吗？", "qixu", "common", 1.0),
        ("您容易头晕或站起时晕眩吗？", "qixu", "common", 1.0),
        ("您比别人容易患感冒吗？", "qixu", "common", 1.0),
        ("您喜欢安静、懒得说话吗？", "qixu", "common", 1.0),
        ("您说话声音低弱无力吗？", "qixu", "common", 1.0),
        ("您活动量稍大就容易出虚汗吗？", "qixu", "common", 1.0),

        # 阳虚质问题 (4个，通用)
        ("您手脚发凉吗？", "yangxu", "common", 1.0),
        ("您胃脘部、背部或腰膝部怕冷吗？", "yangxu", "common", 1.0),
        ("您感到怕冷、衣服比别人穿得多吗？", "yangxu", "common", 1.0),
        ("您比一般人耐受不了寒冷吗？", "yangxu", "common", 1.0),

        # 阴虚质问题 (8个，通用)
        ("您感到手心、脚心发热吗？", "yinxu", "common", 1.0),
        ("您感觉身体、脸上发热吗？", "yinxu", "common", 1.0),
        ("您皮肤或口唇干吗？", "yinxu", "common", 1.0),
        ("您口唇的颜色比一般人红吗？", "yinxu", "common", 1.0),
        ("您容易便秘或大便干燥吗？", "yinxu", "common", 1.0),
        ("您面部两颧潮红或偏红吗？", "yinxu", "common", 1.0),
        ("您感到眼睛干涩吗？", "yinxu", "common", 1.0),
        ("您感到口干咽燥、总想喝水吗？", "yinxu", "common", 1.0),

        # 痰湿质问题 (9个，通用)
        ("您感到胸闷或腹部胀满吗？", "tanshi", "common", 1.0),
        ("您感到身体沉重不轻松或不爽快吗？", "tanshi", "common", 1.0),
        ("您腹部肥满松软吗？", "tanshi", "common", 1.0),
        ("您有额部油脂分泌多的现象吗？", "tanshi", "common", 1.0),
        ("您上眼睑比别人肿吗？", "tanshi", "common", 1.0),
        ("您嘴里有黏黏的感觉吗？", "tanshi", "common", 1.0),
        ("您平时痰多，咽喉部总感到有痰堵着吗？", "tanshi", "common", 1.0),
        ("您舌苔厚腻或有舌苔厚厚的感觉吗？", "tanshi", "common", 1.0),
        ("您容易困倦吗？", "tanshi", "common", 1.0),

        # 湿热质问题 (通用)
        ("您面部或鼻部有油腻感或者油亮发光吗？", "shire", "common", 1.0),
        ("您易生痤疮或疮疖吗？", "shire", "common", 1.0),
        ("您感到口苦或嘴里有异味吗？", "shire", "common", 1.0),
        ("您大便黏滞不爽、有解不尽的感觉吗？", "shire", "common", 1.0),
        ("您小便时尿道有发热感、尿色浓（深）吗？", "shire", "common", 1.0),

        # 湿热质问题 (女性专用)
        ("您带下色黄（白带颜色发黄）吗？", "shire", "female", 1.0),

        # 湿热质问题 (男性专用)
        ("您有阴囊潮湿吗？", "shire", "male", 1.0),

        # 血瘀质问题 (7个，通用)
        ("您的皮肤在不知不觉中会出现青紫瘀斑吗？", "xueyu", "common", 1.0),
        ("您两颧部有细微红丝吗？", "xueyu", "common", 1.0),
        ("您身体上有哪里疼痛吗？", "xueyu", "common", 1.0),
        ("您面色晦黯或容易出现褐斑吗？", "xueyu", "common", 1.0),
        ("您容易有黑眼圈吗？", "xueyu", "common", 1.0),
        ("您容易忘事（健忘）吗？", "xueyu", "common", 1.0),
        ("您口唇颜色偏黯吗？", "xueyu", "common", 1.0),

        # 特禀质问题 (7个，通用)
        ("您没有感冒时也会打喷嚏吗？", "tebing", "common", 1.0),
        ("您没有感冒时也会鼻塞、流鼻涕吗？", "tebing", "common", 1.0),
        ("您有因季节变化、温度变化或异味等原因而咳嗽的现象吗？", "tebing", "common", 1.0),
        ("您容易过敏吗？", "tebing", "common", 1.0),
        ("您的皮肤容易起荨麻疹吗？", "tebing", "common", 1.0),
        ("您的皮肤因过敏出现过紫癜吗？", "tebing", "common", 1.0),
        ("您的皮肤一抓就红，并出现抓痕吗？", "tebing", "common", 1.0),

        # 气郁质问题 (7个，通用)
        ("您感到闷闷不乐、情绪低沉吗？", "qiyu", "common", 1.0),
        ("您容易精神紧张、焦虑不安吗？", "qiyu", "common", 1.0),
        ("您多愁善感、感情脆弱吗？", "qiyu", "common", 1.0),
        ("您容易感到害怕或受到惊吓吗？", "qiyu", "common", 1.0),
        ("您胁肋部或乳房胀痛吗？", "qiyu", "common", 1.0),
        ("您无缘无故叹气吗？", "qiyu", "common", 1.0),
        ("您咽喉部有异物感，且吐之不出、咽之不下吗？", "qiyu", "common", 1.0),

        # 阳虚质问题 (男性专用)
        ("您有夜尿频多吗？", "yangxu", "male", 1.0),
    ]

    question_objects = []

    # 插入问题
    for question_text, dimension, gender, weight in questions_data:
        # 移除反向计分标记符（如果有）
        clean_question_text = question_text.replace('*', '').strip()

        question = ConstitutionQuestion(
            question=clean_question_text,
            dimension=dimension,
            gender=gender,
            weight=weight
        )
        db.session.add(question)
        question_objects.append((question, question_text))  # 保存原始文本

    db.session.commit()
    print(f"✓ 已插入 {len(question_objects)} 个问题")

    # 为每个问题插入选项
    option_count = 0
    for question_obj, original_text in question_objects:
        # 选项文本
        option_texts = [
            "没有（根本不）",
            "很少（有一点）",
            "有时（有些）",
            "经常（相当）",
            "总是（非常）"
        ]

        # 确定是否为反向计分
        is_reverse = '*' in original_text
        dimension = question_obj.dimension

        for i, text in enumerate(option_texts):
            # 默认分数：0, 1, 2, 3, 4
            score = i

            # 处理计分逻辑
            if dimension == "pinghe":
                if is_reverse:
                    # 反向计分：4, 3, 2, 1, 0
                    score = 4 - i
                else:
                    # 正向计分（正常）
                    score = i
            else:
                # 其他维度都是正向计分
                score = i

            option = ConstitutionOption(
                question_id=question_obj.id,
                option_text=text,
                score=score,
                dimension=dimension
            )
            db.session.add(option)
            option_count += 1

    db.session.commit()
    print(f"✓ 已插入 {option_count} 个选项")

    # 显示统计信息
    print("\n📊 体质测试数据统计:")
    from sqlalchemy import func
    questions_by_dimension = db.session.query(
        ConstitutionQuestion.dimension,
        func.count(ConstitutionQuestion.id)
    ).group_by(ConstitutionQuestion.dimension).all()

    for dimension, count in questions_by_dimension:
        print(f"  {dimension}: {count}题")

    print("\n🎉 体质测试数据初始化完成！")


def main():
    with app.app_context():
        # 确保表存在
        db.create_all()

        # 初始化体质测试数据
        init_constitution_test_data()

        # 显示总体统计
        total_questions = ConstitutionQuestion.query.count()
        total_options = ConstitutionOption.query.count()
        print(f"\n📈 总计: {total_questions} 个问题, {total_options} 个选项")


if __name__ == "__main__":
    main()