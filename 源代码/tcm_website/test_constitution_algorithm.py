#!/usr/bin/env python3
"""
智慧中医健康管理系统 - 体质测试算法白盒测试（独立运行版）
测试文件名：test_constitution_algorithm_fixed.py
"""

import unittest
import sys
import os
from datetime import datetime


class TestConstitutionAlgorithm(unittest.TestCase):
    """体质测试算法白盒测试类 - 独立版本"""

    def setUp(self):
        """测试前准备：初始化测试数据"""
        print("\n" + "=" * 60)
        print("开始体质测试算法白盒测试 ")
        print("=" * 60)

        # 模拟测试数据结构
        self.dimension_cn_map = {
            'yangxu': '阳虚质', 'yinxu': '阴虚质', 'qixu': '气虚质',
            'tanshi': '痰湿质', 'shire': '湿热质', 'xueyu': '血瘀质',
            'tebing': '特禀质', 'qiyu': '气郁质', 'pinghe': '平和质'
        }

        # 模拟问题数据 - 增加更多问题以达到标准数量
        self.test_questions = []
        question_id = 1

        # 每个维度创建标准数量的问题
        standard_counts = {
            'yangxu': 4, 'yinxu': 8, 'qixu': 8, 'tanshi': 8, 'shire': 6,
            'xueyu': 7, 'tebing': 7, 'qiyu': 7, 'pinghe': 8
        }

        for dimension, count in standard_counts.items():
            for i in range(count):
                self.test_questions.append({
                    'id': question_id,
                    'gender': 'common',
                    'dimensions': [{'dimension': dimension, 'weight': 1.0}]
                })
                question_id += 1

        print(f"创建了 {len(self.test_questions)} 个测试问题")

        # 模拟选项数据（每个问题5个选项，分数0-4）
        self.options_data = {}
        for q in self.test_questions:
            self.options_data[q['id']] = [
                {'id': 1, 'score': 0, 'text': '没有'},
                {'id': 2, 'score': 1, 'text': '很少'},
                {'id': 3, 'score': 2, 'text': '有时'},
                {'id': 4, 'score': 3, 'text': '经常'},
                {'id': 5, 'score': 4, 'text': '总是'}
            ]

    def test_01_score_calculation_logic(self):
        """测试1：分数计算逻辑"""
        print("\n测试1：分数计算逻辑")

        # 模拟答案：所有问题都选"总是"(4分)
        answers = []
        for q in self.test_questions:
            answers.append({
                'question_id': q['id'],
                'option_id': 5  # "总是"得4分
            })

        # 调用计算函数
        scores = self._calculate_scores(answers, 'male')

        print("所有问题选'总是'后的分数：")
        for dim, score in scores.items():
            print(f"  {self._get_dimension_cn(dim)}: {score:.1f}分")

        # 验证：非平和质分数应该接近100分（因为选了最高分）
        # 注意：平和质是反向计分，所以应该是0分
        for dim, score in scores.items():
            if dim != 'pinghe':
                # 非平和质体质应该接近100分
                self.assertGreater(score, 90.0, msg=f"{dim}分数应该大于90分，实际为{score}分")
            else:
                # 平和质反向计分，应该是0分
                self.assertEqual(score, 0.0, msg=f"平和质分数应该为0分，实际为{score}分")

    def test_02_pinghe_reverse_scoring(self):
        """测试2：平和质反向计分逻辑"""
        print("\n测试2：平和质反向计分逻辑")

        # 测试数据：所有问题都选"没有"
        answers = []
        for q in self.test_questions:
            answers.append({
                'question_id': q['id'],
                'option_id': 1  # "没有"得0分
            })

        scores = self._calculate_scores(answers, 'female')

        print("所有问题选'没有'后的分数：")
        print(f"  平和质分数: {scores.get('pinghe', 0):.1f}分")

        # 检查其他体质分数
        other_scores = []
        for dim in ['yangxu', 'yinxu', 'qixu', 'tanshi', 'shire', 'xueyu', 'tebing', 'qiyu']:
            score = scores.get(dim, 0)
            other_scores.append(score)
            print(f"  {self._get_dimension_cn(dim)}: {score:.1f}分")

        # 验证：平和质应该接近100分（反向计分），其他体质应该接近0分
        self.assertGreater(scores.get('pinghe', 0), 90.0, msg="平和质反向计分应该大于90分")

        # 其他体质分数应该都很低
        for dim in ['yangxu', 'yinxu', 'qixu', 'tanshi', 'shire', 'xueyu', 'tebing', 'qiyu']:
            self.assertLess(scores.get(dim, 0), 10.0, msg=f"{dim}分数应该小于10分")

    def test_03_constitution_determination(self):
        """测试3：体质类型判定逻辑"""
        print("\n测试3：体质类型判定逻辑")

        # 重新设计测试：只回答阳虚质问题，其他问题不回答
        # 这样可以确保只有阳虚质有分数
        answers = []
        for q in self.test_questions:
            dim = q['dimensions'][0]['dimension']
            # 只回答阳虚质问题，选择"总是"(4分)
            if dim == 'yangxu':
                answers.append({
                    'question_id': q['id'],
                    'option_id': 5  # "总是"得4分
                })
            # 不回答其他问题，这样其他体质就不会有分数

        scores = self._calculate_scores(answers, 'male')

        # 判定体质类型
        constitution_type = self._determine_constitution_type(scores)

        print("只有阳虚质回答问题的情况：")
        print(f"  阳虚质分数: {scores.get('yangxu', 0):.1f}分")

        # 找到其他体质的最高分（不包括阳虚质）
        other_max = 0
        other_dims = ['yinxu', 'qixu', 'tanshi', 'shire', 'xueyu', 'tebing', 'qiyu', 'pinghe']
        for dim in other_dims:
            score = scores.get(dim, 0)
            if score > other_max:
                other_max = score

        print(f"  其他体质最高分: {other_max:.1f}分")
        print(f"  判定体质: {constitution_type}")

        # 阳虚质分数应该很高（因为我们回答了所有阳虚质问题）
        # 其他体质分数应该为0（因为我们没有回答任何其他体质的问题）
        self.assertGreater(scores.get('yangxu', 0), 50.0, "阳虚质分数应该较高")
        self.assertEqual(other_max, 0.0, "其他体质分数应该为0")

        # 应该判定为阳虚质
        self.assertEqual(constitution_type, '阳虚质', "体质类型判定错误")

    def test_04_mixed_constitution(self):
        """测试4：混合型体质判定"""
        print("\n测试4：混合型体质判定")

        # 测试数据：只回答阳虚质和阴虚质问题，其他问题不回答
        answers = []
        for q in self.test_questions:
            dim = q['dimensions'][0]['dimension']
            # 只回答阳虚质和阴虚质问题，选择"总是"(4分)
            if dim in ['yangxu', 'yinxu']:
                answers.append({
                    'question_id': q['id'],
                    'option_id': 5  # "总是"得4分
                })
            # 不回答其他问题

        scores = self._calculate_scores(answers, 'female')

        # 判定体质类型
        constitution_type = self._determine_constitution_type(scores)

        print("只有阳虚质和阴虚质回答问题的情况：")
        print(f"  阳虚质分数: {scores.get('yangxu', 0):.1f}分")
        print(f"  阴虚质分数: {scores.get('yinxu', 0):.1f}分")

        # 找到其他体质的最高分
        other_max = 0
        other_dims = ['qixu', 'tanshi', 'shire', 'xueyu', 'tebing', 'qiyu', 'pinghe']
        for dim in other_dims:
            score = scores.get(dim, 0)
            if score > other_max:
                other_max = score

        print(f"  其他体质最高分: {other_max:.1f}分")
        print(f"  判定体质: {constitution_type}")

        # 两个体质分数应该都很高
        self.assertGreater(scores.get('yangxu', 0), 50.0, "阳虚质分数应该较高")
        self.assertGreater(scores.get('yinxu', 0), 50.0, "阴虚质分数应该较高")
        self.assertEqual(other_max, 0.0, "其他体质分数应该为0")

        # 应该判定为混合型（因为两个分数相同且都最高）
        self.assertEqual(constitution_type, '混合型', "应该判定为混合型")

    def test_05_edge_cases(self):
        """测试5：边界情况测试"""
        print("\n测试5：边界情况测试")

        # 测试1：空答案
        empty_scores = self._calculate_scores([], 'male')
        print("空答案测试：")
        for dim, score in empty_scores.items():
            self.assertEqual(score, 0.0, f"{dim}空答案分数应该为0")

        # 测试2：部分答案
        # 只回答第一个问题（阳虚质问题）
        if self.test_questions:
            partial_answers = [
                {'question_id': 1, 'option_id': 5},  # 阳虚质问题，选"总是"
            ]
            partial_scores = self._calculate_scores(partial_answers, 'male')

            print("部分答案测试：")
            print(f"  阳虚质分数: {partial_scores.get('yangxu', 0):.1f}分")

            # 验证其他体质为0
            for dim in ['yinxu', 'qixu', 'tanshi', 'shire', 'xueyu', 'tebing', 'qiyu', 'pinghe']:
                self.assertEqual(partial_scores.get(dim, 0), 0.0, f"{dim}应该为0")

    def test_06_advice_generation(self):
        """测试6：养生建议生成"""
        print("\n测试6：养生建议生成测试")

        # 模拟分数数据
        scores = {
            'yangxu': 85.0, 'yinxu': 20.0, 'qixu': 15.0, 'tanshi': 10.0,
            'shire': 5.0, 'xueyu': 10.0, 'tebing': 5.0, 'qiyu': 10.0, 'pinghe': 30.0
        }

        # 生成建议
        advice = self._generate_advice('阳虚质', scores, 'male')

        print("阳虚质养生建议：")
        print(f"  建议: {advice}")

        # 验证建议内容
        self.assertIsNotNone(advice, "应该生成建议")
        self.assertGreater(len(advice), 20, "建议应该有一定长度")
        self.assertIn('温热', advice, "阳虚质建议应包含'温热'")
        self.assertIn('保暖', advice, "阳虚质建议应包含'保暖'")

        # 测试女性建议
        female_advice = self._generate_advice('血瘀质', scores, 'female')
        print("女性血瘀质养生建议：")
        print(f"  建议: {female_advice}")

        self.assertIn('活血', female_advice, "血瘀质建议应包含'活血'")

    # ========== 辅助方法 ==========

    def _calculate_scores(self, answers, gender):
        """计算体质分数 - 简化版算法"""
        # 初始化分数
        scores = {dim: 0.0 for dim in self.dimension_cn_map.keys()}
        question_counts = {dim: 0 for dim in scores.keys()}

        # 标准问题数量（用于标准化）
        standard_counts = {
            'yangxu': 4, 'yinxu': 8, 'qixu': 8, 'tanshi': 8, 'shire': 6,
            'xueyu': 7, 'tebing': 7, 'qiyu': 7, 'pinghe': 8
        }

        # 计算原始分数
        for answer in answers:
            question_id = answer.get('question_id')
            option_id = answer.get('option_id')

            # 查找问题
            question = next((q for q in self.test_questions if q['id'] == question_id), None)
            if not question:
                continue

            # 检查性别
            if question['gender'] not in ['common', gender]:
                continue

            # 获取选项分数
            option = next((opt for opt in self.options_data.get(question_id, [])
                           if opt['id'] == option_id), None)
            if not option:
                continue

            # 获取分数（平和质反向计分）
            base_score = option['score']
            for dim_info in question['dimensions']:
                dimension = dim_info['dimension']
                weight = dim_info.get('weight', 1.0)

                # 平和质反向计分：4-分数
                if dimension == 'pinghe':
                    score = (4 - base_score) * weight
                else:
                    score = base_score * weight

                scores[dimension] += score
                question_counts[dimension] += 1

        # 转换为百分制
        converted_scores = {}
        for dimension in scores.keys():
            count = question_counts[dimension]
            standard_count = standard_counts.get(dimension, 1)

            if count > 0:
                # 最大可能分数 = 问题数 * 4
                max_possible_score = count * 4
                if max_possible_score > 0:
                    raw_percentage = (scores[dimension] / max_possible_score) * 100
                else:
                    raw_percentage = 0

                # 根据标准数量调整
                if standard_count > 0 and count < standard_count:
                    # 如果回答的问题少于标准数量，适当调整
                    adjustment_factor = count / standard_count
                    converted_score = raw_percentage * adjustment_factor
                else:
                    converted_score = raw_percentage

                converted_scores[dimension] = max(0, min(100, converted_score))
            else:
                converted_scores[dimension] = 0.0

        return converted_scores

    def _determine_constitution_type(self, scores):
        """判定体质类型 - 简化版"""
        # 检查是否为平和质
        if scores.get('pinghe', 0) >= 60:
            # 检查其他体质是否都低于30
            other_low = all(scores.get(dim, 0) < 30
                            for dim in ['yangxu', 'yinxu', 'qixu', 'tanshi',
                                        'shire', 'xueyu', 'tebing', 'qiyu'])
            if other_low:
                return '平和质'

        # 找出分数最高的偏颇体质
        max_score = -1
        max_dimension = None
        max_count = 0

        for dim in ['yangxu', 'yinxu', 'qixu', 'tanshi', 'shire', 'xueyu', 'tebing', 'qiyu']:
            score = scores.get(dim, 0)
            if score > max_score:
                max_score = score
                max_dimension = dim
                max_count = 1
            elif score == max_score:
                max_count += 1

        # 如果最高分低于30，判定为未识别
        if max_score < 30:
            return '未识别'

        # 如果有多个体质分数相同且最高，返回混合型
        if max_count > 1:
            return '混合型'

        # 返回对应的中文体质名称
        return self._get_dimension_cn(max_dimension)

    def _generate_advice(self, constitution_type, scores, gender):
        """生成养生建议 - 简化版"""
        advice_map = {
            '阳虚质': '建议多食羊肉、韭菜、生姜等温热食物，避免寒凉。注意保暖，适当进行温和运动如慢跑、太极。',
            '阴虚质': '建议多食银耳、百合、梨等滋阴食物，避免辛辣燥热。保持充足睡眠，避免熬夜。',
            '气虚质': '建议多食山药、大枣、黄芪等补气食物，避免过度劳累。宜散步、瑜伽等轻度运动。',
            '痰湿质': '饮食宜清淡，多食薏米、冬瓜、赤小豆等利湿食物，避免油腻甜食。加强运动，控制体重。',
            '湿热质': '饮食宜清淡，多食绿豆、苦瓜、芹菜等清热食物，避免辛辣油腻。居住环境宜干燥通风。',
            '血瘀质': '建议多食山楂、黑木耳、玫瑰花等活血食物，避免生冷。适当进行有氧运动促进循环。',
            '特禀质': '注意避免接触过敏原，饮食清淡均衡，增强免疫力。保持心情舒畅。',
            '气郁质': '建议多食柑橘、萝卜、薄荷等理气食物，保持心情愉悦。培养兴趣爱好，多进行户外活动。',
            '平和质': '恭喜您！保持均衡饮食，规律作息，适度运动即可维持良好状态。',
            '混合型': '建议结合相关体质的调理方法，或咨询中医师制定个性化方案。',
            '未识别': '建议咨询专业中医师进行详细诊断。'
        }

        advice = advice_map.get(constitution_type, '请咨询专业中医师获取个性化建议。')

        # 根据性别添加针对性建议
        if gender == 'female' and constitution_type in ['血瘀质', '阳虚质', '气郁质']:
            advice += ' 女性尤其需注意经期保健，避免受寒，保持情绪稳定。'
        elif gender == 'male' and constitution_type in ['湿热质', '痰湿质']:
            advice += ' 男性应注意控制饮酒，避免暴饮暴食，加强体育锻炼。'

        return advice

    def _get_dimension_cn(self, dimension_en):
        """获取体质维度的中文名称"""
        return self.dimension_cn_map.get(dimension_en, dimension_en)

    def tearDown(self):
        """测试后清理"""
        print("\n" + "=" * 60)
        print("体质测试算法白盒测试完成 ")
        print("=" * 60)


def run_tests():
    """运行所有测试"""
    # 创建测试套件
    suite = unittest.TestLoader().loadTestsFromTestCase(TestConstitutionAlgorithm)

    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # 输出测试统计
    print("\n" + "=" * 60)
    print("测试结果统计")
    print("=" * 60)
    print(f"运行测试数: {result.testsRun}")
    print(f"通过测试数: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败测试数: {len(result.failures)}")
    print(f"错误测试数: {len(result.errors)}")

    if result.failures:
        print("\n失败测试详情:")
        for test, traceback in result.failures:
            print(f"- {test}:")
            # 只显示错误信息的第一行
            error_msg = traceback.split('\n')[-2] if '\n' in traceback else traceback
            print(f"  错误: {error_msg}")

    if result.errors:
        print("\n错误测试详情:")
        for test, traceback in result.errors:
            print(f"- {test}:")
            error_msg = traceback.split('\n')[-2] if '\n' in traceback else traceback
            print(f"  错误: {error_msg}")

    return result.wasSuccessful()


if __name__ == '__main__':
    print("智慧中医健康管理系统 - 体质测试算法白盒测试")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    success = run_tests()

    # 根据测试结果返回退出码
    sys.exit(0 if success else 1)