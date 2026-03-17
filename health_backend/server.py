#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import http.server
import socketserver
import json
import hashlib
import jwt
from datetime import datetime, timedelta, date
import psycopg2
from psycopg2.extras import RealDictCursor
import os
import sys
from urllib.parse import urlparse, parse_qs
import mimetypes
import socket
import io
import base64
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import traceback
from decimal import Decimal
import re

# ========== 数据库配置 ==========
DB_CONFIG = {
    "host": "192.168.145.130",
    "port": "5432",
    "database": "health_db",
    "user": "zhan4473",
    "password": "zhan4473@1234",
    "client_encoding": "utf8"
}

SECRET_KEY = "health_system_secret_key_2025!@#$%"
PORT = 8000


# ========== 数据库操作类 ==========
class HealthDB:
    def __init__(self):
        self.db_config = DB_CONFIG
        self.secret_key = SECRET_KEY
        self.connection = None
        self.connect()

    def connect(self):
        try:
            conn = psycopg2.connect(**self.db_config)
            conn.autocommit = True
            print(f"✅ 成功连接到 openGauss 数据库")
            print(f"   主机: {self.db_config['host']}:{self.db_config['port']}")
            print(f"   数据库: {self.db_config['database']}")
            self.connection = conn
            return conn
        except Exception as e:
            print(f"❌ 数据库连接失败: {e}")
            return None

    def get_cursor(self):
        if not self.connection or self.connection.closed:
            self.connect()
        return self.connection.cursor(cursor_factory=RealDictCursor)

    def execute_query(self, query, params=None, fetchone=False, fetchall=False):
        cursor = None
        try:
            cursor = self.get_cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)

            if fetchone:
                result = cursor.fetchone()
            elif fetchall:
                result = cursor.fetchall()
            else:
                result = cursor.rowcount

            return result
        except Exception as e:
            print(f"❌ SQL执行错误: {e}")
            print(f"   查询: {query}")
            print(f"   参数: {params}")
            if self.connection:
                try:
                    self.connection.rollback()
                except:
                    pass
            raise e
        finally:
            if cursor:
                cursor.close()

    # ========== 验证函数 ==========
    def validate_medical_record_type(self, record_type):
        """验证医疗记录类型是否为有效值"""
        valid_types = ['就诊', '检查', '手术', '用药', '体检']
        return record_type in valid_types

    # ========== BMI相关函数 ==========
    def get_user_bmi_info(self, user_id):
        """获取用户BMI相关信息"""
        try:
            query = """
                SELECT 
                    bmi_value,
                    bmi_category,
                    last_weight,
                    last_weight_date,
                    height
                FROM health.get_user_bmi_info(%s)
            """
            result = self.execute_query(query, (user_id,), fetchone=True)

            if result:
                return {
                    'bmi_value': float(result['bmi_value']) if result['bmi_value'] else None,
                    'bmi_category': result['bmi_category'],
                    'last_weight': float(result['last_weight']) if result['last_weight'] else None,
                    'last_weight_date': str(result['last_weight_date']) if result['last_weight_date'] else None,
                    'height': float(result['height']) if result['height'] else None
                }
            else:
                return None
        except Exception as e:
            print(f"获取BMI信息错误: {e}")
            return None

    # ========== 忘记密码相关函数 ==========
    def verify_user_identity(self, username, email):
        """验证用户身份"""
        try:
            query = """
                SELECT user_id FROM health.users 
                WHERE username = %s AND email = %s AND is_active = TRUE
            """
            user = self.execute_query(query, (username, email), fetchone=True)
            return user is not None
        except Exception as e:
            print(f"验证用户身份错误: {e}")
            return False

    def reset_user_password(self, username, email, new_password):
        """重置用户密码"""
        try:
            # 验证用户
            query = """
                SELECT user_id FROM health.users 
                WHERE username = %s AND email = %s AND is_active = TRUE
            """
            user = self.execute_query(query, (username, email), fetchone=True)

            if not user:
                return False, "用户不存在或邮箱不正确"

            # 生成新的密码哈希
            password_hash = hashlib.sha256(new_password.encode()).hexdigest()

            # 更新密码
            update_query = """
                UPDATE health.users 
                SET password_hash = %s, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = %s
            """
            self.execute_query(update_query, (password_hash, user['user_id']))

            return True, "密码重置成功"
        except Exception as e:
            print(f"重置密码错误: {e}")
            return False, str(e)

    # ========== 图表生成功能==========
    def generate_chart(self, user_id, chart_type, days=30, chart_format='png'):
        try:
            plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
            plt.rcParams['axes.unicode_minus'] = False

            print(f"正在生成 {chart_type} 图表，用户ID: {user_id}, 天数: {days}")

            if chart_type == 'weight':
                query = f"""
                    SELECT record_date, weight 
                    FROM health.basic_health_records 
                    WHERE user_id = %s 
                    AND weight IS NOT NULL
                    AND record_date >= CURRENT_DATE - INTERVAL '{days} days'
                    ORDER BY record_date
                """
                data = self.execute_query(query, (user_id,), fetchall=True)
                print(f"体重数据查询结果: {len(data)} 条记录")

                if not data:
                    return self.generate_empty_chart("体重数据", f"最近{days}天暂无体重数据")

                dates = [row['record_date'] for row in data]
                weights = [float(row['weight']) for row in data]

                # 确保日期是datetime对象
                date_objs = []
                for d in dates:
                    if isinstance(d, str):
                        try:
                            date_objs.append(datetime.strptime(d, '%Y-%m-%d'))
                        except:
                            try:
                                date_objs.append(datetime.strptime(d, '%Y-%m-%d %H:%M:%S'))
                            except:
                                date_objs.append(datetime.now())
                    else:
                        date_objs.append(d)

                date_labels = [d.strftime('%m-%d') for d in date_objs]

                # 创建图表
                fig, ax = plt.subplots(figsize=(10, 6))
                if len(weights) > 1:
                    ax.plot(date_labels, weights, 'b-o', linewidth=2, markersize=6, label='体重变化')
                else:
                    ax.plot(date_labels, weights, 'bo', linewidth=2, markersize=8, label='体重')

                ax.set_title(f'体重变化趋势 (最近{days}天)', fontsize=14, fontweight='bold')
                ax.set_ylabel('体重 (kg)', fontsize=12)
                ax.set_xlabel('日期', fontsize=12)
                ax.grid(True, alpha=0.3)
                ax.tick_params(axis='x', rotation=45)

                # 添加数值标签
                for i, (date, weight) in enumerate(zip(date_labels, weights)):
                    ax.text(i, weight, f'{weight:.1f}', ha='center', va='bottom', fontsize=9)

                plt.tight_layout()

            elif chart_type == 'blood_pressure':
                query = f"""
                    SELECT record_date, systolic_pressure, diastolic_pressure 
                    FROM health.basic_health_records 
                    WHERE user_id = %s 
                    AND record_date >= CURRENT_DATE - INTERVAL '{days} days'
                    AND (systolic_pressure IS NOT NULL OR diastolic_pressure IS NOT NULL)
                    ORDER BY record_date
                """
                data = self.execute_query(query, (user_id,), fetchall=True)
                print(f"血压数据查询结果: {len(data)} 条记录")

                if not data:
                    return self.generate_empty_chart("血压数据", f"最近{days}天暂无血压数据")

                dates = []
                systolic = []
                diastolic = []

                for row in data:
                    if row['systolic_pressure'] is not None or row['diastolic_pressure'] is not None:
                        dates.append(row['record_date'])
                        systolic.append(row['systolic_pressure'])
                        diastolic.append(row['diastolic_pressure'])

                if not dates:
                    return self.generate_empty_chart("血压数据", f"最近{days}天暂无有效血压数据")

                # 日期格式化
                date_objs = []
                for d in dates:
                    if isinstance(d, str):
                        try:
                            date_objs.append(datetime.strptime(d, '%Y-%m-%d'))
                        except:
                            try:
                                date_objs.append(datetime.strptime(d, '%Y-%m-%d %H:%M:%S'))
                            except:
                                date_objs.append(datetime.now())
                    else:
                        date_objs.append(d)

                date_labels = [d.strftime('%m-%d') for d in date_objs]

                fig, ax = plt.subplots(figsize=(10, 6))

                has_systolic = False
                has_diastolic = False

                # 绘制收缩压
                systolic_indices = []
                systolic_values = []
                for i, val in enumerate(systolic):
                    if val is not None:
                        systolic_indices.append(i)
                        systolic_values.append(float(val))

                if systolic_values:
                    has_systolic = True
                    ax.plot([date_labels[i] for i in systolic_indices], systolic_values,
                            'r-o', label='收缩压', linewidth=2, markersize=4)

                # 绘制舒张压
                diastolic_indices = []
                diastolic_values = []
                for i, val in enumerate(diastolic):
                    if val is not None:
                        diastolic_indices.append(i)
                        diastolic_values.append(float(val))

                if diastolic_values:
                    has_diastolic = True
                    ax.plot([date_labels[i] for i in diastolic_indices], diastolic_values,
                            'b-s', label='舒张压', linewidth=2, markersize=4)

                if not has_systolic and not has_diastolic:
                    return self.generate_empty_chart("血压数据", "没有有效的血压数据")

                ax.set_title(f'血压变化趋势 (最近{days}天)', fontsize=14, fontweight='bold')
                ax.set_ylabel('血压 (mmHg)', fontsize=12)
                ax.set_xlabel('日期', fontsize=12)

                if has_systolic or has_diastolic:
                    ax.legend()

                ax.grid(True, alpha=0.3)
                ax.tick_params(axis='x', rotation=45)

                plt.tight_layout()

            elif chart_type == 'heart_rate':
                query = f"""
                    SELECT record_date, heart_rate 
                    FROM health.basic_health_records 
                    WHERE user_id = %s 
                    AND record_date >= CURRENT_DATE - INTERVAL '{days} days'
                    ORDER BY record_date
                """
                data = self.execute_query(query, (user_id,), fetchall=True)
                print(f"心率数据查询结果: {len(data)} 条记录")

                if not data:
                    return self.generate_empty_chart("心率数据", f"最近{days}天暂无心率数据")

                # 过滤有效数据
                valid_data = []
                for row in data:
                    if row['heart_rate'] is not None:
                        try:
                            # 确保可以转换为浮点数
                            float(row['heart_rate'])
                            valid_data.append(row)
                        except:
                            continue

                if not valid_data:
                    return self.generate_empty_chart("心率数据", f"最近{days}天暂无有效心率数据")

                dates = [row['record_date'] for row in valid_data]
                heart_rates = [float(row['heart_rate']) for row in valid_data]

                # 日期格式化
                date_objs = []
                for d in dates:
                    if isinstance(d, str):
                        try:
                            date_objs.append(datetime.strptime(d, '%Y-%m-%d'))
                        except:
                            try:
                                date_objs.append(datetime.strptime(d, '%Y-%m-%d %H:%M:%S'))
                            except:
                                date_objs.append(datetime.now())
                    else:
                        date_objs.append(d)

                date_labels = [d.strftime('%m-%d') for d in date_objs]

                fig, ax = plt.subplots(figsize=(10, 6))

                if len(heart_rates) > 1:
                    ax.plot(date_labels, heart_rates, 'g-^', linewidth=2, markersize=4)
                else:
                    ax.plot(date_labels, heart_rates, 'g^', linewidth=2, markersize=8)

                ax.set_title(f'心率变化趋势 (最近{days}天)', fontsize=14, fontweight='bold')
                ax.set_ylabel('心率 (bpm)', fontsize=12)
                ax.set_xlabel('日期', fontsize=12)
                ax.grid(True, alpha=0.3)
                ax.tick_params(axis='x', rotation=45)

                plt.tight_layout()

            elif chart_type == 'sleep':
                query = f"""
                    SELECT record_date, sleep_hours 
                    FROM health.basic_health_records 
                    WHERE user_id = %s 
                    AND record_date >= CURRENT_DATE - INTERVAL '{days} days'
                    ORDER BY record_date
                """
                data = self.execute_query(query, (user_id,), fetchall=True)
                print(f"睡眠数据查询结果: {len(data)} 条记录")

                if not data:
                    return self.generate_empty_chart("睡眠数据", f"最近{days}天暂无睡眠数据")

                # 过滤有效数据
                valid_data = []
                for row in data:
                    if row['sleep_hours'] is not None:
                        try:
                            # 确保可以转换为浮点数
                            float(row['sleep_hours'])
                            valid_data.append(row)
                        except:
                            continue

                if not valid_data:
                    return self.generate_empty_chart("睡眠数据", f"最近{days}天暂无有效睡眠数据")

                dates = [row['record_date'] for row in valid_data]
                sleep_hours = [float(row['sleep_hours']) for row in valid_data]

                # 日期格式化
                date_objs = []
                for d in dates:
                    if isinstance(d, str):
                        try:
                            date_objs.append(datetime.strptime(d, '%Y-%m-%d'))
                        except:
                            try:
                                date_objs.append(datetime.strptime(d, '%Y-%m-%d %H:%M:%S'))
                            except:
                                date_objs.append(datetime.now())
                    else:
                        date_objs.append(d)

                date_labels = [d.strftime('%m-%d') for d in date_objs]

                fig, ax = plt.subplots(figsize=(10, 6))

                bars = ax.bar(date_labels, sleep_hours, color='purple', alpha=0.7)
                ax.set_title(f'睡眠时长变化 (最近{days}天)', fontsize=14, fontweight='bold')
                ax.set_ylabel('睡眠时间 (小时)', fontsize=12)
                ax.set_xlabel('日期', fontsize=12)
                ax.axhline(y=7, color='green', linestyle='--', alpha=0.5, label='推荐时长(7小时)')
                ax.legend()
                ax.tick_params(axis='x', rotation=45)

                # 添加数值
                for bar in bars:
                    height = bar.get_height()
                    ax.text(bar.get_x() + bar.get_width() / 2., height,
                            f'{height:.1f}', ha='center', va='bottom', fontsize=8)

                plt.tight_layout()

            elif chart_type == 'bmi':
                # BMI图表生成
                # 获取用户身高
                user_query = "SELECT height FROM health.users WHERE user_id = %s"
                user = self.execute_query(user_query, (user_id,), fetchone=True)

                if not user or not user['height']:
                    return self.generate_empty_chart("BMI数据", "请先设置身高信息")

                height = float(user['height']) / 100  # 转换为米

                # 获取体重数据
                query = f"""
                    SELECT record_date, weight 
                    FROM health.basic_health_records 
                    WHERE user_id = %s 
                    AND weight IS NOT NULL
                    AND record_date >= CURRENT_DATE - INTERVAL '{days} days'
                    ORDER BY record_date
                """
                data = self.execute_query(query, (user_id,), fetchall=True)

                if not data:
                    return self.generate_empty_chart("BMI数据", f"最近{days}天无体重数据")

                # 计算BMI
                dates = [row['record_date'] for row in data]
                bmi_values = []

                for row in data:
                    if row['weight']:
                        bmi = float(row['weight']) / (height * height)
                        bmi_values.append(round(bmi, 1))

                # 日期格式化
                date_objs = []
                for d in dates:
                    if isinstance(d, str):
                        try:
                            date_objs.append(datetime.strptime(d, '%Y-%m-%d'))
                        except:
                            try:
                                date_objs.append(datetime.strptime(d, '%Y-%m-%d %H:%M:%S'))
                            except:
                                date_objs.append(datetime.now())
                    else:
                        date_objs.append(d)

                date_labels = [d.strftime('%m-%d') for d in date_objs]

                # 生成图表
                fig, ax = plt.subplots(figsize=(10, 6))

                if len(bmi_values) > 1:
                    ax.plot(date_labels, bmi_values, 'm-*', linewidth=2, markersize=6, label='BMI变化')
                else:
                    ax.plot(date_labels, bmi_values, 'm*', linewidth=2, markersize=8, label='BMI')

                # 添加健康范围线
                ax.axhline(y=18.5, color='orange', linestyle='--', alpha=0.5, label='偏瘦界限')
                ax.axhline(y=24, color='green', linestyle='--', alpha=0.5, label='正常界限')
                ax.axhline(y=28, color='red', linestyle='--', alpha=0.5, label='肥胖界限')

                ax.fill_between(range(len(date_labels)), 18.5, 24, alpha=0.2, color='green', label='正常范围')

                ax.set_title(f'BMI变化趋势 (最近{days}天)', fontsize=14, fontweight='bold')
                ax.set_ylabel('BMI指数', fontsize=12)
                ax.set_xlabel('日期', fontsize=12)
                ax.grid(True, alpha=0.3)
                ax.tick_params(axis='x', rotation=45)
                ax.legend()

                # 添加数值标签
                for i, (date, bmi) in enumerate(zip(date_labels, bmi_values)):
                    ax.text(i, bmi, f'{bmi}', ha='center', va='bottom', fontsize=9)

                plt.tight_layout()

            else:
                return self.generate_empty_chart("图表类型", "不支持的图表类型")

            # 保存图表到内存
            buf = io.BytesIO()
            plt.savefig(buf, format=chart_format, dpi=100, bbox_inches='tight')
            buf.seek(0)
            plt.close('all')

            return buf.getvalue()
        except Exception as e:
            print(f"生成图表错误: {e}")
            traceback.print_exc()
            plt.close('all')
            return self.generate_empty_chart("错误", "生成图表失败")

    def generate_empty_chart(self, title, message):
        """生成空数据图表"""
        try:
            plt.figure(figsize=(8, 6))
            plt.text(0.5, 0.5, f'{title}\n{message}',
                     horizontalalignment='center', verticalalignment='center',
                     fontsize=14, transform=plt.gca().transAxes)
            plt.axis('off')

            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
            buf.seek(0)
            plt.close()

            return buf.getvalue()
        except:
            return None

    # ========== 其他方法 ==========
    def create_user(self, username, email, password, full_name, birth_date=None, gender=None, height=None):
        try:
            check_query = """
                SELECT user_id FROM health.users 
                WHERE username = %s OR email = %s
            """
            existing = self.execute_query(check_query, (username, email), fetchone=True)

            if existing:
                return False, "用户名或邮箱已存在"

            password_hash = hashlib.sha256(password.encode()).hexdigest()

            insert_query = """
                INSERT INTO health.users 
                (username, email, password_hash, full_name, birth_date, gender, height, is_active) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING user_id
            """

            result = self.execute_query(insert_query,
                                        (username, email, password_hash, full_name,
                                         birth_date, gender, height, True),
                                        fetchone=True)

            if result:
                try:
                    role_query = """
                        SELECT role_id FROM health.roles WHERE role_name = 'USER'
                    """
                    role = self.execute_query(role_query, fetchone=True)

                    if role:
                        user_role_query = """
                            INSERT INTO health.user_roles (user_id, role_id)
                            VALUES (%s, %s)
                        """
                        self.execute_query(user_role_query, (result['user_id'], role['role_id']))
                except Exception as e:
                    print(f"⚠️  角色分配失败，但用户创建成功: {e}")

            return True, result['user_id'] if result else None
        except Exception as e:
            return False, str(e)

    def update_user_profile(self, user_id, data):
        """更新用户个人资料"""
        try:
            update_fields = []
            params = []

            if 'full_name' in data and data['full_name']:
                update_fields.append("full_name = %s")
                params.append(data['full_name'])

            if 'birth_date' in data and data['birth_date']:
                update_fields.append("birth_date = %s")
                params.append(data['birth_date'])

            if 'gender' in data and data['gender']:
                update_fields.append("gender = %s")
                params.append(data['gender'])

            if 'height' in data and data['height']:
                try:
                    value = float(data['height'])
                    update_fields.append("height = %s")
                    params.append(value)
                except:
                    pass

            if 'target_weight' in data and data['target_weight']:
                try:
                    value = float(data['target_weight'])
                    update_fields.append("target_weight = %s")
                    params.append(value)
                except:
                    pass

            if not update_fields:
                return True, "没有要更新的字段"

            update_fields.append("updated_at = CURRENT_TIMESTAMP")
            params.append(user_id)

            query = f"""
                UPDATE health.users 
                SET {', '.join(update_fields)}
                WHERE user_id = %s
            """

            result = self.execute_query(query, params)
            if result > 0:
                return True, "更新成功"
            else:
                return False, "用户不存在或没有变化"
        except Exception as e:
            return False, str(e)

    def authenticate_user(self, username, password):
        try:
            password_hash = hashlib.sha256(password.encode()).hexdigest()

            query = """
                SELECT user_id, username, email, full_name, birth_date, gender, height,
                       target_weight, created_at, last_login_at
                FROM health.users 
                WHERE username = %s AND password_hash = %s AND is_active = TRUE
            """
            user = self.execute_query(query, (username, password_hash), fetchone=True)

            return user
        except Exception as e:
            print(f"认证错误: {e}")
            return None

    def get_user_by_id(self, user_id):
        try:
            query = """
                SELECT user_id, username, email, full_name, birth_date, gender, height, 
                       target_weight, created_at, last_login_at
                FROM health.users 
                WHERE user_id = %s AND is_active = TRUE
            """
            return self.execute_query(query, (user_id,), fetchone=True)
        except Exception as e:
            print(f"获取用户错误: {e}")
            return None

    # ========== JWT Token 管理 ==========
    def generate_token(self, user_id, username):
        try:
            payload = {
                'user_id': user_id,
                'username': username,
                'exp': datetime.utcnow() + timedelta(hours=24),
                'iat': datetime.utcnow()
            }
            token = jwt.encode(payload, self.secret_key, algorithm='HS256')
            return token
        except Exception as e:
            print(f"生成Token错误: {e}")
            return None

    def verify_token(self, token):
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

    # ========== 健康记录管理 ==========
    def add_health_record(self, user_id, data):
        try:
            record_date = data.get('record_date', datetime.now().strftime('%Y-%m-%d'))

            check_query = """
                SELECT record_id FROM health.basic_health_records 
                WHERE user_id = %s AND record_date = %s
            """
            existing = self.execute_query(check_query, (user_id, record_date), fetchone=True)

            if existing:
                update_query = """
                    UPDATE health.basic_health_records 
                    SET weight = %s, systolic_pressure = %s, 
                        diastolic_pressure = %s, heart_rate = %s, 
                        sleep_hours = %s, notes = %s, updated_at = CURRENT_TIMESTAMP
                    WHERE record_id = %s
                    RETURNING record_id
                """

                result = self.execute_query(update_query, (
                    data.get('weight'),
                    data.get('systolic_pressure'),
                    data.get('diastolic_pressure'),
                    data.get('heart_rate'),
                    data.get('sleep_hours'),
                    data.get('notes', ''),
                    existing['record_id']
                ), fetchone=True)
            else:
                insert_query = """
                    INSERT INTO health.basic_health_records 
                    (user_id, record_date, weight, systolic_pressure, 
                     diastolic_pressure, heart_rate, sleep_hours, notes)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING record_id
                """

                result = self.execute_query(insert_query, (
                    user_id,
                    record_date,
                    data.get('weight'),
                    data.get('systolic_pressure'),
                    data.get('diastolic_pressure'),
                    data.get('heart_rate'),
                    data.get('sleep_hours'),
                    data.get('notes', '')
                ), fetchone=True)

            return True, result['record_id'] if result else None
        except Exception as e:
            return False, str(e)

    def delete_health_record(self, record_id, user_id):
        """删除健康记录"""
        try:
            query = """
                DELETE FROM health.basic_health_records 
                WHERE record_id = %s AND user_id = %s
                RETURNING record_id
            """

            result = self.execute_query(query, (record_id, user_id), fetchone=True)
            if result:
                return True, result['record_id']
            else:
                return False, "记录不存在或无权限删除"
        except Exception as e:
            print(f"删除健康记录错误: {e}")
            return False, str(e)

    def get_user_records(self, user_id, days=30):
        """获取健康记录"""
        try:
            query = f"""
                SELECT record_id, record_date, weight, systolic_pressure, 
                       diastolic_pressure, heart_rate, sleep_hours, notes
                FROM health.basic_health_records 
                WHERE user_id = %s 
                AND record_date >= CURRENT_DATE - INTERVAL '{days} days'
                ORDER BY record_date DESC
            """
            records = self.execute_query(query, (user_id,), fetchall=True)
            return records or []
        except Exception as e:
            print(f"获取记录错误: {e}")
            return []

    # ========== 用户统计信息==========
    def get_user_stats(self, user_id):
        """获取用户统计数据"""
        try:
            stats = {}

            user = self.get_user_by_id(user_id)
            if user:
                stats['username'] = user['username']
                stats['full_name'] = user['full_name']
                stats['height'] = user['height']
                stats['gender'] = user['gender']

                if user['birth_date']:
                    try:
                        if isinstance(user['birth_date'], str):
                            birth_date = datetime.strptime(user['birth_date'], '%Y-%m-%d').date()
                        elif isinstance(user['birth_date'], date):
                            birth_date = user['birth_date']
                        else:
                            birth_date = user['birth_date'].date()

                        today = date.today()
                        age = today.year - birth_date.year - (
                                (today.month, today.day) < (birth_date.month, birth_date.day))
                        stats['age'] = age
                    except Exception as e:
                        print(f"计算年龄错误: {e}")
                        stats['age'] = None
                else:
                    stats['age'] = None

            query_latest = """
                SELECT weight, systolic_pressure, diastolic_pressure, heart_rate, sleep_hours
                FROM health.basic_health_records 
                WHERE user_id = %s 
                ORDER BY record_date DESC 
                LIMIT 1
            """
            latest = self.execute_query(query_latest, (user_id,), fetchone=True)
            if latest:
                stats['latest'] = latest

            query_count = """
                SELECT COUNT(*) as count FROM health.basic_health_records WHERE user_id = %s
            """
            total_records = self.execute_query(query_count, (user_id,), fetchone=True)
            stats['total_records'] = total_records['count'] if total_records else 0

            bmi_info = self.get_user_bmi_info(user_id)
            if bmi_info:
                stats['bmi'] = bmi_info

            return stats
        except Exception as e:
            print(f"获取统计错误: {e}")
            traceback.print_exc()
            return {}

    def get_advanced_stats(self, user_id):
        """获取高级统计数据"""
        try:
            stats = {}

            query_records = """
                SELECT record_date, weight, systolic_pressure, diastolic_pressure, heart_rate 
                FROM health.basic_health_records 
                WHERE user_id = %s 
                AND record_date >= CURRENT_DATE - INTERVAL '30 days'
                ORDER BY record_date
            """
            records = self.execute_query(query_records, (user_id,), fetchall=True)

            if records:
                weights = [float(r['weight']) for r in records if r['weight'] is not None]
                if weights:
                    stats['weight_stats'] = {
                        'min': min(weights),
                        'max': max(weights),
                        'avg': sum(weights) / len(weights),
                        'trend': '上升' if len(weights) > 1 and weights[-1] > weights[0] else '下降' if len(
                            weights) > 1 and weights[-1] < weights[0] else '稳定',
                        'change': weights[-1] - weights[0] if len(weights) > 1 else 0
                    }

                systolic_list = [float(r['systolic_pressure']) for r in records if r['systolic_pressure'] is not None]
                diastolic_list = [float(r['diastolic_pressure']) for r in records if
                                  r['diastolic_pressure'] is not None]

                if systolic_list:
                    stats['systolic_stats'] = {
                        'min': min(systolic_list),
                        'max': max(systolic_list),
                        'avg': sum(systolic_list) / len(systolic_list)
                    }

                if diastolic_list:
                    stats['diastolic_stats'] = {
                        'min': min(diastolic_list),
                        'max': max(diastolic_list),
                        'avg': sum(diastolic_list) / len(diastolic_list)
                    }

            return stats
        except Exception as e:
            print(f"获取高级统计错误: {e}")
            return {}

    # ========== 饮食记录管理 ==========
    def add_diet_record(self, user_id, data):
        """添加饮食记录"""
        try:
            meal_time = data.get('meal_time')

            # 如果没有提供用餐时间，使用当前时间
            if not meal_time:
                meal_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            # 处理可能的格式问题
            if 'T' in meal_time:
                meal_time = meal_time.replace('T', ' ')

            # 确保时间格式正确
            try:
                # 尝试解析时间
                if len(meal_time) == 16:  # 格式: YYYY-MM-DD HH:MM
                    meal_time = meal_time + ':00'
                    dt = datetime.strptime(meal_time, '%Y-%m-%d %H:%M:%S')
                elif len(meal_time) == 19:  # 格式: YYYY-MM-DD HH:MM:SS
                    dt = datetime.strptime(meal_time, '%Y-%m-%d %H:%M:%S')
                elif len(meal_time) == 10:  # 格式: YYYY-MM-DD
                    meal_time = meal_time + ' 12:00:00'
                    dt = datetime.strptime(meal_time, '%Y-%m-%d %H:%M:%S')
                else:
                    # 如果格式无法识别，使用当前时间
                    print(f"⚠️  无法识别的用餐时间格式: {meal_time}, 使用当前时间")
                    meal_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    dt = datetime.strptime(meal_time, '%Y-%m-%d %H:%M:%S')

                # 检查是否为未来时间（如果约束不允许未来时间）
                now = datetime.now()
                if dt > now:
                    print(f"⚠️  用餐时间 {dt} 在未来，调整为当前时间 {now}")
                    meal_time = now.strftime('%Y-%m-%d %H:%M:%S')
                    dt = now

                # 检查是否为太早的时间（例如1900年以前）
                if dt.year < 2000:
                    print(f"⚠️  用餐时间 {dt} 太早，调整为当前时间 {now}")
                    meal_time = now.strftime('%Y-%m-%d %H:%M:%S')

            except ValueError as e:
                print(f"⚠️  用餐时间解析错误: {e}, 使用当前时间")
                meal_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            # 处理热量值
            calories = data.get('calories')
            if calories is not None and calories != '':
                try:
                    calories = Decimal(str(calories))
                    if calories < 0:
                        calories = Decimal('0')
                except:
                    calories = Decimal('0')
            else:
                calories = Decimal('0')

            # 处理份量值
            try:
                quantity = Decimal(str(data.get('quantity', 1.0)))
                if quantity <= 0:
                    quantity = Decimal('1.0')
            except:
                quantity = Decimal('1.0')

            query = """
                INSERT INTO health.diet_records 
                (user_id, meal_time, meal_type, food_name, food_category, 
                 quantity, unit, calories, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING diet_id
            """

            result = self.execute_query(query, (
                user_id,
                meal_time,
                data.get('meal_type', '正餐'),
                data.get('food_name', ''),
                data.get('food_category', '其他'),
                quantity,
                data.get('unit', '份'),
                calories,
                data.get('notes', '')
            ), fetchone=True)

            return True, result['diet_id'] if result else None
        except Exception as e:
            print(f"添加饮食记录错误: {e}")
            traceback.print_exc()

            # 检查是否是约束违反错误
            error_msg = str(e)
            if "valid_meal_time" in error_msg:
                return False, "用餐时间不符合要求（请确保不是未来时间且格式正确）"
            elif "check constraint" in error_msg.lower():
                return False, "数据验证失败，请检查输入数据的有效性"

            return False, str(e)

    def get_diet_records(self, user_id, days=30):
        """获取饮食记录"""
        try:
            query = f"""
                SELECT diet_id, user_id, meal_time, meal_type, food_name, 
                       food_category, quantity, unit, calories, notes, created_at
                FROM health.diet_records 
                WHERE user_id = %s 
                AND meal_time >= CURRENT_TIMESTAMP - INTERVAL '{days} days'
                ORDER BY meal_time DESC
            """
            records = self.execute_query(query, (user_id,), fetchall=True)
            return records or []
        except Exception as e:
            print(f"获取饮食记录错误: {e}")
            return []

    def get_diet_record_by_id(self, diet_id, user_id):
        """获取单个饮食记录"""
        try:
            query = """
                SELECT diet_id, user_id, meal_time, meal_type, food_name, 
                       food_category, quantity, unit, calories, notes, created_at
                FROM health.diet_records 
                WHERE diet_id = %s AND user_id = %s
            """
            record = self.execute_query(query, (diet_id, user_id), fetchone=True)
            return record
        except Exception as e:
            print(f"获取单个饮食记录错误: {e}")
            return None

    def update_diet_record(self, diet_id, user_id, data):
        """更新饮食记录"""
        try:
            meal_time = data.get('meal_time')

            update_fields = []
            params = []

            if 'meal_time' in data and data['meal_time']:
                meal_time = data['meal_time']

                # 处理可能的格式问题
                if 'T' in meal_time:
                    meal_time = meal_time.replace('T', ' ')

                # 确保时间格式正确
                try:
                    if len(meal_time) == 16:  # 格式: YYYY-MM-DD HH:MM
                        meal_time = meal_time + ':00'
                        dt = datetime.strptime(meal_time, '%Y-%m-%d %H:%M:%S')
                    elif len(meal_time) == 19:  # 格式: YYYY-MM-DD HH:MM:SS
                        dt = datetime.strptime(meal_time, '%Y-%m-%d %H:%M:%S')
                    elif len(meal_time) == 10:  # 格式: YYYY-MM-DD
                        meal_time = meal_time + ' 12:00:00'
                        dt = datetime.strptime(meal_time, '%Y-%m-%d %H:%M:%S')
                    else:
                        # 如果格式无法识别，不更新时间字段
                        print(f"⚠️  无法识别的用餐时间格式: {meal_time}, 跳过更新")
                        meal_time = None

                    if meal_time:
                        # 检查是否为未来时间
                        now = datetime.now()
                        if dt > now:
                            print(f"⚠️  用餐时间 {dt} 在未来，调整为当前时间 {now}")
                            meal_time = now.strftime('%Y-%m-%d %H:%M:%S')

                        # 检查是否为太早的时间
                        if dt.year < 2000:
                            print(f"⚠️  用餐时间 {dt} 太早，调整为当前时间 {now}")
                            meal_time = now.strftime('%Y-%m-%d %H:%M:%S')

                        update_fields.append("meal_time = %s")
                        params.append(meal_time)

                except ValueError as e:
                    print(f"⚠️  用餐时间解析错误: {e}, 跳过更新时间")

            # 处理其他字段...
            if 'meal_type' in data:
                update_fields.append("meal_type = %s")
                params.append(data['meal_type'])

            if 'food_name' in data:
                update_fields.append("food_name = %s")
                params.append(data['food_name'])

            if 'food_category' in data:
                update_fields.append("food_category = %s")
                params.append(data['food_category'])

            if 'quantity' in data:
                try:
                    update_fields.append("quantity = %s")
                    params.append(Decimal(str(data['quantity'])))
                except:
                    pass

            if 'unit' in data:
                update_fields.append("unit = %s")
                params.append(data['unit'])

            if 'calories' in data:
                try:
                    calories = Decimal(str(data['calories']))
                    if calories < 0:
                        calories = Decimal('0')
                    update_fields.append("calories = %s")
                    params.append(calories)
                except:
                    pass

            if 'notes' in data:
                update_fields.append("notes = %s")
                params.append(data.get('notes', ''))

            if not update_fields:
                return False, "没有要更新的字段"

            params.append(diet_id)
            params.append(user_id)

            query = f"""
                UPDATE health.diet_records 
                SET {', '.join(update_fields)}
                WHERE diet_id = %s AND user_id = %s
                RETURNING diet_id
            """

            result = self.execute_query(query, params, fetchone=True)

            if result:
                return True, result['diet_id']
            else:
                return False, "记录不存在或无权限修改"
        except Exception as e:
            print(f"更新饮食记录错误: {e}")
            traceback.print_exc()

            # 检查是否是约束违反错误
            error_msg = str(e)
            if "valid_meal_time" in error_msg:
                return False, "用餐时间不符合要求（请确保不是未来时间且格式正确）"

            return False, str(e)

    def delete_diet_record(self, diet_id, user_id):
        """删除饮食记录"""
        try:
            query = """
                DELETE FROM health.diet_records 
                WHERE diet_id = %s AND user_id = %s
                RETURNING diet_id
            """

            result = self.execute_query(query, (diet_id, user_id), fetchone=True)
            if result:
                return True, result['diet_id']
            else:
                return False, "记录不存在或无权限删除"
        except Exception as e:
            print(f"删除饮食记录错误: {e}")
            return False, str(e)

    # ========== 运动记录管理 ==========
    def add_exercise_record(self, user_id, data):
        """添加运动记录"""
        try:
            exercise_date = data.get('exercise_date', datetime.now().strftime('%Y-%m-%d'))

            if not exercise_date:
                exercise_date = datetime.now().strftime('%Y-%m-%d')

            start_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            end_time = (datetime.now() + timedelta(minutes=int(data.get('duration_minutes', 30)))).strftime(
                '%Y-%m-%d %H:%M:%S')

            query = """
                INSERT INTO health.exercise_records 
                (user_id, exercise_date, exercise_type, start_time, end_time,
                 duration_minutes, calories_burned, intensity, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING exercise_id
            """

            result = self.execute_query(query, (
                user_id,
                exercise_date,
                data.get('exercise_type', '其他'),
                start_time,
                end_time,
                int(data.get('duration_minutes', 30)),
                int(data.get('calories_burned', 0)) if data.get('calories_burned') else None,
                data.get('intensity', '中'),
                data.get('notes', '')
            ), fetchone=True)

            return True, result['exercise_id'] if result else None
        except Exception as e:
            print(f"添加运动记录错误: {e}")
            traceback.print_exc()
            return False, str(e)

    def get_exercise_records(self, user_id, days=30, exercise_type=None):
        """获取运动记录 """
        try:
            base_query = f"""
                SELECT exercise_id, user_id, exercise_date, exercise_type, start_time,
                       end_time, duration_minutes, calories_burned, intensity, notes, created_at
                FROM health.exercise_records 
                WHERE user_id = %s 
            """

            params = [user_id]

            # 时间筛选
            if days != 'all':
                base_query += f" AND exercise_date >= CURRENT_DATE - INTERVAL '{days} days'"

            # 类型筛选
            if exercise_type:
                base_query += " AND exercise_type = %s"
                params.append(exercise_type)

            base_query += " ORDER BY exercise_date DESC"

            records = self.execute_query(base_query, tuple(params), fetchall=True)
            return records or []
        except Exception as e:
            print(f"获取运动记录错误: {e}")
            return []

    def get_exercise_record_by_id(self, exercise_id, user_id):
        """获取单个运动记录"""
        try:
            query = """
                SELECT exercise_id, user_id, exercise_date, exercise_type, start_time,
                       end_time, duration_minutes, calories_burned, intensity, notes, created_at
                FROM health.exercise_records 
                WHERE exercise_id = %s AND user_id = %s
            """
            record = self.execute_query(query, (exercise_id, user_id), fetchone=True)
            return record
        except Exception as e:
            print(f"获取单个运动记录错误: {e}")
            return None

    def update_exercise_record(self, exercise_id, user_id, data):
        """更新运动记录"""
        try:
            exercise_date = data.get('exercise_date')
            if not exercise_date:
                exercise_date = datetime.now().strftime('%Y-%m-%d')

            query = """
                UPDATE health.exercise_records 
                SET exercise_date = %s, exercise_type = %s,
                    duration_minutes = %s, calories_burned = %s,
                    intensity = %s, notes = %s, updated_at = CURRENT_TIMESTAMP
                WHERE exercise_id = %s AND user_id = %s
                RETURNING exercise_id
            """

            result = self.execute_query(query, (
                exercise_date,
                data.get('exercise_type', '其他'),
                int(data.get('duration_minutes', 30)),
                int(data.get('calories_burned', 0)) if data.get('calories_burned') else None,
                data.get('intensity', '中'),
                data.get('notes', ''),
                exercise_id,
                user_id
            ), fetchone=True)

            if result:
                return True, result['exercise_id']
            else:
                return False, "记录不存在或无权限修改"
        except Exception as e:
            print(f"更新运动记录错误: {e}")
            traceback.print_exc()
            return False, str(e)

    def delete_exercise_record(self, exercise_id, user_id):
        """删除运动记录"""
        try:
            query = """
                DELETE FROM health.exercise_records 
                WHERE exercise_id = %s AND user_id = %s
                RETURNING exercise_id
            """

            result = self.execute_query(query, (exercise_id, user_id), fetchone=True)
            if result:
                return True, result['exercise_id']
            else:
                return False, "记录不存在或无权限删除"
        except Exception as e:
            print(f"删除运动记录错误: {e}")
            return False, str(e)

    # ========== 医疗记录管理 ==========
    def add_medical_record(self, user_id, data):
        """添加医疗记录"""
        try:
            record_date = data.get('record_date', datetime.now().strftime('%Y-%m-%d'))

            if not record_date:
                record_date = datetime.now().strftime('%Y-%m-%d')

            # 验证记录类型
            record_type = data.get('record_type', '就诊')
            if not self.validate_medical_record_type(record_type):
                return False, f"无效的记录类型: {record_type}，请使用: 就诊, 检查, 手术, 用药, 体检"

            query = """
                INSERT INTO health.medical_records 
                (user_id, record_date, record_type, hospital_name, 
                 doctor_name, symptoms, diagnosis, medication_name, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING medical_id
            """

            result = self.execute_query(query, (
                user_id,
                record_date,
                record_type,
                data.get('hospital_name', ''),
                data.get('doctor_name', ''),
                data.get('symptoms', ''),
                data.get('diagnosis', ''),
                data.get('medication_name', ''),
                data.get('notes', '')
            ), fetchone=True)

            return True, result['medical_id'] if result else None
        except Exception as e:
            print(f"添加医疗记录错误: {e}")
            return False, str(e)

    def get_medical_records(self, user_id, days=365, keyword=None):
        """获取医疗记录 """
        try:
            base_query = f"""
                SELECT medical_id, user_id, record_date, record_type, hospital_name,
                       doctor_name, symptoms, diagnosis, medication_name, notes, created_at
                FROM health.medical_records 
                WHERE user_id = %s 
            """

            params = [user_id]

            # 时间筛选
            if days != 'all':
                base_query += f" AND record_date >= CURRENT_DATE - INTERVAL '{days} days'"

            # 关键字搜索
            if keyword:
                keyword_pattern = f"%{keyword}%"
                base_query += """ AND (
                    symptoms ILIKE %s OR 
                    diagnosis ILIKE %s OR 
                    hospital_name ILIKE %s OR 
                    notes ILIKE %s
                )"""
                params.extend([keyword_pattern, keyword_pattern, keyword_pattern, keyword_pattern])

            base_query += " ORDER BY record_date DESC"

            records = self.execute_query(base_query, tuple(params), fetchall=True)
            return records or []
        except Exception as e:
            print(f"获取医疗记录错误: {e}")
            return []

    def get_medical_record_by_id(self, medical_id, user_id):
        """获取单个医疗记录"""
        try:
            query = """
                SELECT medical_id, user_id, record_date, record_type, hospital_name,
                       doctor_name, symptoms, diagnosis, medication_name, notes, created_at
                FROM health.medical_records 
                WHERE medical_id = %s AND user_id = %s
            """
            record = self.execute_query(query, (medical_id, user_id), fetchone=True)
            return record
        except Exception as e:
            print(f"获取单个医疗记录错误: {e}")
            return None

    def update_medical_record(self, medical_id, user_id, data):
        """更新医疗记录"""
        try:
            record_date = data.get('record_date')
            if not record_date:
                record_date = datetime.now().strftime('%Y-%m-%d')

            # 验证记录类型
            record_type = data.get('record_type', '就诊')
            if not self.validate_medical_record_type(record_type):
                return False, f"无效的记录类型: {record_type}，请使用: 就诊, 检查, 手术, 用药, 体检"

            query = """
                UPDATE health.medical_records 
                SET record_date = %s, record_type = %s, hospital_name = %s,
                    doctor_name = %s, symptoms = %s, diagnosis = %s,
                    medication_name = %s, notes = %s, updated_at = CURRENT_TIMESTAMP
                WHERE medical_id = %s AND user_id = %s
                RETURNING medical_id
            """

            result = self.execute_query(query, (
                record_date,
                record_type,
                data.get('hospital_name', ''),
                data.get('doctor_name', ''),
                data.get('symptoms', ''),
                data.get('diagnosis', ''),
                data.get('medication_name', ''),
                data.get('notes', ''),
                medical_id,
                user_id
            ), fetchone=True)

            if result:
                return True, result['medical_id']
            else:
                return False, "记录不存在或无权限修改"
        except Exception as e:
            print(f"更新医疗记录错误: {e}")
            return False, str(e)

    def delete_medical_record(self, medical_id, user_id):
        """删除医疗记录"""
        try:
            query = """
                DELETE FROM health.medical_records 
                WHERE medical_id = %s AND user_id = %s
                RETURNING medical_id
            """

            result = self.execute_query(query, (medical_id, user_id), fetchone=True)
            if result:
                return True, result['medical_id']
            else:
                return False, "记录不存在或无权限删除"
        except Exception as e:
            print(f"删除医疗记录错误: {e}")
            return False, str(e)

    def generate_health_report(self, user_id, days=30):
        """生成详细健康报告"""
        try:
            report = {
                'user_info': self.get_user_by_id(user_id),
                'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'period': f'最近{days}天',
                'summary': self.get_user_stats(user_id),
                'stats': self.get_advanced_stats(user_id),
                'recommendations': []
            }

            records = self.get_user_records(user_id, days)

            if records:
                weights = [float(r['weight']) for r in records if r['weight'] is not None]
                if weights and len(weights) > 0:
                    avg_weight = sum(weights) / len(weights)
                    if len(weights) > 1:
                        trend = "上升" if weights[-1] > weights[0] else "下降" if weights[-1] < weights[0] else "稳定"
                        change = weights[-1] - weights[0]
                    else:
                        trend = "稳定"
                        change = 0

                    report['weight_analysis'] = {
                        'avg': avg_weight,
                        'trend': trend,
                        'change': change
                    }

                systolic_list = [float(r['systolic_pressure']) for r in records if r['systolic_pressure'] is not None]
                diastolic_list = [float(r['diastolic_pressure']) for r in records if
                                  r['diastolic_pressure'] is not None]

                if systolic_list:
                    report['systolic_analysis'] = {
                        'avg': sum(systolic_list) / len(systolic_list),
                        'count': len(systolic_list)
                    }

                if diastolic_list:
                    report['diastolic_analysis'] = {
                        'avg': sum(diastolic_list) / len(diastolic_list),
                        'count': len(diastolic_list)
                    }

                recommendations = []
                if weights:
                    if weights[-1] > 80:
                        recommendations.append("建议控制饮食，减少高热量食物摄入")
                    elif weights[-1] < 50:
                        recommendations.append("建议增加营养摄入，特别是优质蛋白质")

                if systolic_list:
                    last_systolic = systolic_list[-1] if systolic_list else None
                    if last_systolic and last_systolic > 140:
                        recommendations.append("您的收缩压偏高，建议监测血压并咨询医生")
                    elif last_systolic and last_systolic < 90:
                        recommendations.append("您的收缩压偏低，注意补充水分和营养")

                report['recommendations'] = recommendations

            return report
        except Exception as e:
            print(f"生成健康报告错误: {e}")
            return {}


# ========== HTTP 请求处理器 ==========
class HealthRequestHandler(http.server.BaseHTTPRequestHandler):
    db = HealthDB()

    def do_GET(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        print(f"[GET] {path}")

        if path == '/' or path == '/index.html':
            self.send_response(302)
            self.send_header('Location', '/login')
            self.end_headers()
            return

        pages = {
            '/login': ('templates/login.html', 'text/html'),
            '/dashboard': ('templates/dashboard.html', 'text/html'),
            '/register': ('templates/register.html', 'text/html'),
            '/profile': ('templates/profile.html', 'text/html'),
            '/charts': ('templates/charts.html', 'text/html'),
            '/report': ('templates/report.html', 'text/html'),
            '/reports': ('templates/reports.html', 'text/html'),
            '/comprehensive': ('templates/comprehensive.html', 'text/html'),
            '/records': ('templates/records.html', 'text/html'),
            '/forgot-password': ('templates/forgot_password.html', 'text/html'),
        }

        if path in pages:
            self.serve_file(*pages[path])
            return

        if path.startswith('/chart/'):
            self.handle_chart_request(path, parsed_path)
            return

        if path.startswith('/static/'):
            self.serve_static_file(path)
            return

        if path.startswith('/api/'):
            self.handle_api_request('GET', parsed_path)
            return

        try:
            self.send_error(404, "Not Found")
        except:
            # 如果发送错误失败，尝试简单响应
            try:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"404 Not Found")
            except:
                pass

    def do_POST(self):
        self.handle_request_with_data('POST')

    def do_PUT(self):
        self.handle_request_with_data('PUT')

    def do_DELETE(self):
        self.handle_request_with_data('DELETE')

    def handle_request_with_data(self, method):
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        print(f"[{method}] {path}")

        content_length = int(self.headers.get('Content-Length', 0))
        post_data = b''
        if content_length > 0:
            post_data = self.rfile.read(content_length)

        data = {}
        if post_data:
            try:
                data = json.loads(post_data.decode('utf-8'))
            except:
                data = {}

        if path.startswith('/api/'):
            self.handle_api_request(method, parsed_path, data)
            return

        self.send_error(404, "API不存在")

    def serve_file(self, filepath, content_type):
        try:
            if not os.path.exists(filepath):
                print(f"文件不存在: {filepath}")
                self.send_error(404, "File not found")
                return

            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            self.send_response(200)
            self.send_header('Content-type', content_type + '; charset=utf-8')
            self.send_header('Content-length', len(content.encode('utf-8')))
            self.end_headers()
            self.wfile.write(content.encode('utf-8'))
        except Exception as e:
            print(f"提供文件错误: {e}")
            self.send_error(500, "服务器错误")

    def serve_static_file(self, path):
        try:
            filepath = path[1:]
            if not os.path.exists(filepath):
                self.send_error(404, "File not found")
                return

            if filepath.endswith('.css'):
                content_type = 'text/css'
            elif filepath.endswith('.js'):
                content_type = 'application/javascript'
            elif filepath.endswith('.png'):
                content_type = 'image/png'
            elif filepath.endswith('.jpg') or filepath.endswith('.jpeg'):
                content_type = 'image/jpeg'
            else:
                content_type = 'application/octet-stream'

            with open(filepath, 'rb') as f:
                content = f.read()

            self.send_response(200)
            self.send_header('Content-type', content_type)
            self.send_header('Content-length', len(content))
            self.end_headers()
            self.wfile.write(content)

        except Exception as e:
            print(f"提供静态文件错误: {e}")
            self.send_error(500, "服务器错误")

    def handle_chart_request(self, path, parsed_path):
        """处理图表请求"""
        try:
            print(f"\n{'=' * 60}")
            print(f"[图表请求] 路径: {path}")
            print(f"[图表请求] 完整URL: {self.path}")
            print(f"[图表请求] 请求头:")
            for key, value in self.headers.items():
                print(f"  {key}: {value}")

            token = self.get_token_from_header()
            print(f"[图表请求] 从请求头获取的Token: {'存在' if token else '不存在'}")
            if token:
                print(f"[图表请求] Token前20位: {token[:20]}...")

            if not token:
                self.send_error(401, "未授权")
                return

            payload = self.db.verify_token(token)
            if not payload:
                print(f"[图表请求] Token验证失败或已过期")
                self.send_error(401, "Token无效或已过期")
                return

            user_id = payload['user_id']
            print(f"[图表请求] 用户ID: {user_id}")

            query_params = parse_qs(parsed_path.query)
            print(f"[图表请求] 查询参数: {query_params}")

            chart_path_parts = path.split('/')
            if len(chart_path_parts) < 3:
                print(f"[图表请求] 无效的图表路径: {path}")
                self.send_error(400, "无效的图表请求")
                return

            chart_type = chart_path_parts[2]
            print(f"[图表请求] 图表类型: {chart_type}")

            days = int(query_params.get('days', [30])[0]) if 'days' in query_params else 30
            chart_format = query_params.get('format', ['png'])[0] if 'format' in query_params else 'png'

            print(f"[图表请求] 天数: {days}, 格式: {chart_format}")
            print(f"[图表请求] 开始生成图表...")

            chart_data = self.db.generate_chart(user_id, chart_type, days, chart_format)

            if chart_data:
                print(f"[图表请求] 图表生成成功，数据大小: {len(chart_data)} 字节")
                self.send_response(200)
                if chart_format == 'png':
                    self.send_header('Content-type', 'image/png')
                elif chart_format == 'jpg':
                    self.send_header('Content-type', 'image/jpeg')
                elif chart_format == 'svg':
                    self.send_header('Content-type', 'image/svg+xml')
                self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
                self.send_header('Pragma', 'no-cache')
                self.send_header('Expires', '0')
                self.end_headers()
                self.wfile.write(chart_data)
                print(f"[图表请求] 图表已发送")
            else:
                print(f"[图表请求] 图表生成失败")
                self.send_error(500, "生成图表失败")

            print(f"{'=' * 60}\n")

        except Exception as e:
            print(f"[图表请求] 错误: {e}")
            traceback.print_exc()
            self.send_error(500, "生成图表失败")

    def handle_api_request(self, method, parsed_path, data=None):
        path = parsed_path.path
        query_params = parse_qs(parsed_path.query)

        api_handlers = {
            ('POST', '/api/register'): self.handle_register,
            ('POST', '/api/login'): self.handle_login,
            ('POST', '/api/update-profile'): self.handle_update_profile,
            ('GET', '/api/user-info'): self.handle_get_user_info,

            ('POST', '/api/verify-identity'): self.handle_verify_identity,
            ('POST', '/api/reset-password'): self.handle_reset_password,

            ('POST', '/api/health-record'): self.handle_add_health_record,
            ('GET', '/api/health-records'): self.handle_get_health_records,
            ('GET', '/api/user-stats'): self.handle_get_user_stats,
            ('GET', '/api/advanced-stats'): self.handle_get_advanced_stats,

            ('POST', '/api/diet-record'): self.handle_add_diet_record,
            ('PUT', '/api/diet-record'): self.handle_update_diet_record,
            ('DELETE', '/api/diet-record'): self.handle_delete_diet_record,
            ('GET', '/api/diet-record-detail'): self.handle_get_diet_record_detail,
            ('GET', '/api/diet-records'): self.handle_get_diet_records,

            ('POST', '/api/exercise-record'): self.handle_add_exercise_record,
            ('PUT', '/api/exercise-record'): self.handle_update_exercise_record,
            ('DELETE', '/api/exercise-record'): self.handle_delete_exercise_record,
            ('GET', '/api/exercise-record-detail'): self.handle_get_exercise_record_detail,
            ('GET', '/api/exercise-records'): self.handle_get_exercise_records,

            ('POST', '/api/medical-record'): self.handle_add_medical_record,
            ('PUT', '/api/medical-record'): self.handle_update_medical_record,
            ('DELETE', '/api/medical-record'): self.handle_delete_medical_record,
            ('GET', '/api/medical-record-detail'): self.handle_get_medical_record_detail,
            ('GET', '/api/medical-records'): self.handle_get_medical_records,

            ('GET', '/api/generate-report'): self.handle_generate_report,
            ('GET', '/api/comprehensive-stats'): self.handle_comprehensive_stats,
            ('DELETE', '/api/health-record'): self.handle_delete_health_record,
        }

        handler = api_handlers.get((method, path))
        if handler:
            if method == 'GET':
                handler(query_params)
            else:
                handler(data)
        else:
            print(f"API未找到: {method} {path}")
            self.send_json_response(404, {'success': False, 'message': 'API not found'})

    def get_token_from_header(self):
        auth_header = self.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            return auth_header[7:]
        return None

    def verify_auth_token(self):
        token = self.get_token_from_header()
        if not token:
            return None
        return self.db.verify_token(token)

    def send_json_response(self, status_code, data):
        response = json.dumps(data, ensure_ascii=False, default=str)

        self.send_response(status_code)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.send_header('Content-length', len(response.encode('utf-8')))
        self.end_headers()
        self.wfile.write(response.encode('utf-8'))

    # ========== API 处理方法 ==========
    def handle_delete_health_record(self, data):
        """处理删除健康记录请求"""
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']

            if 'record_id' not in data or not data['record_id']:
                self.send_json_response(400, {
                    'success': False,
                    'message': '缺少记录ID'
                })
                return

            record_id = int(data['record_id'])
            success, result = self.db.delete_health_record(record_id, user_id)

            if success:
                self.send_json_response(200, {
                    'success': True,
                    'message': '健康记录删除成功',
                    'record_id': result
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': result
                })
        except Exception as e:
            print(f"删除健康记录错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'删除失败: {str(e)}'
            })

    def handle_verify_identity(self, data):
        """处理验证身份请求"""
        try:
            if 'username' not in data or 'email' not in data:
                self.send_json_response(400, {
                    'success': False,
                    'message': '请提供用户名和邮箱'
                })
                return

            username = data['username']
            email = data['email']

            is_valid = self.db.verify_user_identity(username, email)

            if is_valid:
                self.send_json_response(200, {
                    'success': True,
                    'message': '身份验证成功'
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': '用户名或邮箱不正确'
                })
        except Exception as e:
            print(f"验证身份处理错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'验证失败: {str(e)}'
            })

    def handle_reset_password(self, data):
        """处理重置密码请求"""
        try:
            required_fields = ['username', 'email', 'new_password']
            for field in required_fields:
                if field not in data or not data[field]:
                    self.send_json_response(400, {
                        'success': False,
                        'message': f'缺少{field}字段'
                    })
                    return

            success, result = self.db.reset_user_password(
                data['username'],
                data['email'],
                data['new_password']
            )

            if success:
                self.send_json_response(200, {
                    'success': True,
                    'message': result
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': result
                })
        except Exception as e:
            print(f"重置密码处理错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'重置密码失败: {str(e)}'
            })

    def handle_register(self, data):
        try:
            required_fields = ['username', 'email', 'password', 'full_name', 'birth_date', 'gender', 'height']
            missing_fields = []
            for field in required_fields:
                if field not in data or not data[field]:
                    missing_fields.append(field)

            if missing_fields:
                self.send_json_response(400, {
                    'success': False,
                    'message': f'缺少必要字段: {", ".join(missing_fields)}'
                })
                return

            success, result = self.db.create_user(
                data['username'],
                data['email'],
                data['password'],
                data['full_name'],
                data['birth_date'],
                data['gender'],
                float(data['height'])
            )

            if success:
                self.send_json_response(200, {
                    'success': True,
                    'message': '注册成功',
                    'user_id': result
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': result
                })
        except Exception as e:
            print(f"注册处理错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'服务器错误: {str(e)}'
            })

    def handle_update_profile(self, data):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            success, result = self.db.update_user_profile(user_id, data)

            if success:
                self.send_json_response(200, {
                    'success': True,
                    'message': result
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': result
                })
        except Exception as e:
            print(f"更新资料错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'更新失败: {str(e)}'
            })

    def handle_login(self, data):
        try:
            if 'username' not in data or 'password' not in data:
                self.send_json_response(400, {
                    'success': False,
                    'message': '请提供用户名和密码'
                })
                return

            user = self.db.authenticate_user(data['username'], data['password'])

            if user:
                token = self.db.generate_token(user['user_id'], user['username'])

                try:
                    update_query = """
                        UPDATE health.users 
                        SET last_login_at = CURRENT_TIMESTAMP 
                        WHERE user_id = %s
                    """
                    self.db.execute_query(update_query, (user['user_id'],))
                except:
                    pass

                self.send_json_response(200, {
                    'success': True,
                    'token': token,
                    'user': {
                        'user_id': user['user_id'],
                        'username': user['username'],
                        'full_name': user['full_name'],
                        'email': user['email'],
                        'birth_date': str(user['birth_date']) if user['birth_date'] else None,
                        'gender': user['gender'],
                        'height': float(user['height']) if user['height'] else None,
                        'target_weight': float(user['target_weight']) if user['target_weight'] else None
                    }
                })
            else:
                self.send_json_response(401, {
                    'success': False,
                    'message': '用户名或密码错误'
                })
        except Exception as e:
            print(f"登录处理错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'登录失败: {str(e)}'
            })

    def handle_get_user_info(self, query_params):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            user = self.db.get_user_by_id(user_id)

            if user:
                self.send_json_response(200, {
                    'success': True,
                    'user': user
                })
            else:
                self.send_json_response(404, {
                    'success': False,
                    'message': '用户不存在'
                })
        except Exception as e:
            print(f"获取用户信息错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'获取用户信息失败: {str(e)}'
            })

    def handle_add_health_record(self, data):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            success, result = self.db.add_health_record(user_id, data)

            if success:
                self.send_json_response(200, {
                    'success': True,
                    'message': '记录添加成功',
                    'record_id': result
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': result
                })
        except Exception as e:
            print(f"添加记录错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'添加记录失败: {str(e)}'
            })

    def handle_get_user_stats(self, query_params):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            stats = self.db.get_user_stats(user_id)

            self.send_json_response(200, {
                'success': True,
                'stats': stats
            })
        except Exception as e:
            print(f"获取统计错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'获取统计数据失败: {str(e)}'
            })

    def handle_add_diet_record(self, data):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            success, result = self.db.add_diet_record(user_id, data)

            if success:
                self.send_json_response(200, {
                    'success': True,
                    'message': '饮食记录添加成功',
                    'diet_id': result
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': result
                })
        except Exception as e:
            print(f"添加饮食记录错误: {e}")
            traceback.print_exc()
            self.send_json_response(500, {
                'success': False,
                'message': f'添加失败: {str(e)}'
            })

    def handle_update_diet_record(self, data):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']

            if 'diet_id' not in data or not data['diet_id']:
                self.send_json_response(400, {
                    'success': False,
                    'message': '缺少记录ID'
                })
                return

            diet_id = int(data['diet_id'])
            success, result = self.db.update_diet_record(diet_id, user_id, data)

            if success:
                self.send_json_response(200, {
                    'success': True,
                    'message': '饮食记录更新成功',
                    'diet_id': result
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': result
                })
        except Exception as e:
            print(f"更新饮食记录错误: {e}")
            traceback.print_exc()
            self.send_json_response(500, {
                'success': False,
                'message': f'更新失败: {str(e)}'
            })

    def handle_get_diet_record_detail(self, query_params):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            diet_id = int(query_params.get('id', [0])[0])

            if diet_id <= 0:
                self.send_json_response(400, {
                    'success': False,
                    'message': '无效的记录ID'
                })
                return

            record = self.db.get_diet_record_by_id(diet_id, user_id)

            if record:
                if record['meal_time']:
                    try:
                        if isinstance(record['meal_time'], str):
                            dt = datetime.strptime(record['meal_time'], '%Y-%m-%d %H:%M:%S')
                        else:
                            dt = record['meal_time']
                        record['meal_time'] = dt.strftime('%Y-%m-%dT%H:%M')
                    except:
                        record['meal_time'] = ''

                self.send_json_response(200, {
                    'success': True,
                    'record': record
                })
            else:
                self.send_json_response(404, {
                    'success': False,
                    'message': '记录不存在'
                })
        except Exception as e:
            print(f"获取饮食记录详情错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'获取失败: {str(e)}'
            })

    def handle_delete_diet_record(self, data):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']

            if 'diet_id' not in data or not data['diet_id']:
                self.send_json_response(400, {
                    'success': False,
                    'message': '缺少记录ID'
                })
                return

            diet_id = int(data['diet_id'])
            success, result = self.db.delete_diet_record(diet_id, user_id)

            if success:
                self.send_json_response(200, {
                    'success': True,
                    'message': '饮食记录删除成功',
                    'diet_id': result
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': result
                })
        except Exception as e:
            print(f"删除饮食记录错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'删除失败: {str(e)}'
            })

    def handle_get_diet_records(self, query_params):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            days = int(query_params.get('days', [30])[0])

            records = self.db.get_diet_records(user_id, days)

            self.send_json_response(200, {
                'success': True,
                'records': records
            })
        except Exception as e:
            print(f"获取饮食记录错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'获取失败: {str(e)}'
            })

    def handle_add_exercise_record(self, data):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            success, result = self.db.add_exercise_record(user_id, data)

            if success:
                self.send_json_response(200, {
                    'success': True,
                    'message': '运动记录添加成功',
                    'exercise_id': result
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': result
                })
        except Exception as e:
            print(f"添加运动记录错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'操作失败: {str(e)}'
            })

    def handle_update_exercise_record(self, data):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']

            if 'exercise_id' not in data or not data['exercise_id']:
                self.send_json_response(400, {
                    'success': False,
                    'message': '缺少记录ID'
                })
                return

            exercise_id = int(data['exercise_id'])
            success, result = self.db.update_exercise_record(exercise_id, user_id, data)

            if success:
                self.send_json_response(200, {
                    'success': True,
                    'message': '运动记录更新成功',
                    'exercise_id': result
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': result
                })
        except Exception as e:
            print(f"更新运动记录错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'操作失败: {str(e)}'
            })

    def handle_get_exercise_record_detail(self, query_params):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            exercise_id = int(query_params.get('id', [0])[0])

            if exercise_id <= 0:
                self.send_json_response(400, {
                    'success': False,
                    'message': '无效的记录ID'
                })
                return

            record = self.db.get_exercise_record_by_id(exercise_id, user_id)

            if record:
                self.send_json_response(200, {
                    'success': True,
                    'record': record
                })
            else:
                self.send_json_response(404, {
                    'success': False,
                    'message': '记录不存在'
                })
        except Exception as e:
            print(f"获取运动记录详情错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'获取失败: {str(e)}'
            })

    def handle_delete_exercise_record(self, data):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']

            if 'exercise_id' not in data or not data['exercise_id']:
                self.send_json_response(400, {
                    'success': False,
                    'message': '缺少记录ID'
                })
                return

            exercise_id = int(data['exercise_id'])
            success, result = self.db.delete_exercise_record(exercise_id, user_id)

            if success:
                self.send_json_response(200, {
                    'success': True,
                    'message': '运动记录删除成功',
                    'exercise_id': result
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': result
                })
        except Exception as e:
            print(f"删除运动记录错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'删除失败: {str(e)}'
            })

    def handle_get_exercise_records(self, query_params):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            days = query_params.get('days', [30])[0]
            exercise_type = query_params.get('exercise_type', [None])[0]

            # 处理"全部"选项
            if days == 'all':
                days = 'all'
            else:
                days = int(days)

            records = self.db.get_exercise_records(user_id, days, exercise_type)

            self.send_json_response(200, {
                'success': True,
                'records': records
            })
        except Exception as e:
            print(f"获取运动记录错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'获取失败: {str(e)}'
            })

    def handle_add_medical_record(self, data):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            success, result = self.db.add_medical_record(user_id, data)

            if success:
                self.send_json_response(200, {
                    'success': True,
                    'message': '医疗记录添加成功',
                    'medical_id': result
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': result
                })
        except Exception as e:
            print(f"添加医疗记录错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'操作失败: {str(e)}'
            })

    def handle_update_medical_record(self, data):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']

            if 'medical_id' not in data or not data['medical_id']:
                self.send_json_response(400, {
                    'success': False,
                    'message': '缺少记录ID'
                })
                return

            medical_id = int(data['medical_id'])
            success, result = self.db.update_medical_record(medical_id, user_id, data)

            if success:
                self.send_json_response(200, {
                    'success': True,
                    'message': '医疗记录更新成功',
                    'medical_id': result
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': result
                })
        except Exception as e:
            print(f"更新医疗记录错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'操作失败: {str(e)}'
            })

    def handle_get_medical_record_detail(self, query_params):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            medical_id = int(query_params.get('id', [0])[0])

            if medical_id <= 0:
                self.send_json_response(400, {
                    'success': False,
                    'message': '无效的记录ID'
                })
                return

            record = self.db.get_medical_record_by_id(medical_id, user_id)

            if record:
                self.send_json_response(200, {
                    'success': True,
                    'record': record
                })
            else:
                self.send_json_response(404, {
                    'success': False,
                    'message': '记录不存在'
                })
        except Exception as e:
            print(f"获取医疗记录详情错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'获取失败: {str(e)}'
            })

    def handle_delete_medical_record(self, data):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']

            if 'medical_id' not in data or not data['medical_id']:
                self.send_json_response(400, {
                    'success': False,
                    'message': '缺少记录ID'
                })
                return

            medical_id = int(data['medical_id'])
            success, result = self.db.delete_medical_record(medical_id, user_id)

            if success:
                self.send_json_response(200, {
                    'success': True,
                    'message': '医疗记录删除成功',
                    'medical_id': result
                })
            else:
                self.send_json_response(400, {
                    'success': False,
                    'message': result
                })
        except Exception as e:
            print(f"删除医疗记录错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'删除失败: {str(e)}'
            })

    def handle_get_medical_records(self, query_params):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            days = query_params.get('days', [365])[0]
            keyword = query_params.get('keyword', [None])[0]

            # 处理"全部"选项
            if days == 'all':
                days = 'all'
            else:
                days = int(days)

            records = self.db.get_medical_records(user_id, days, keyword)

            self.send_json_response(200, {
                'success': True,
                'records': records
            })
        except Exception as e:
            print(f"获取医疗记录错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'获取失败: {str(e)}'
            })

    def handle_generate_report(self, query_params):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            days = int(query_params.get('days', [30])[0])

            report = self.db.generate_health_report(user_id, days)

            if report:
                self.send_json_response(200, {
                    'success': True,
                    'report': report
                })
            else:
                self.send_json_response(404, {
                    'success': False,
                    'message': '暂无数据生成报告'
                })
        except Exception as e:
            print(f"生成报告错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'生成报告失败: {str(e)}'
            })

    def handle_comprehensive_stats(self, query_params):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']

            stats = {
                'health': self.db.get_user_stats(user_id),
                'advanced': self.db.get_advanced_stats(user_id),
                'diet_count': len(self.db.get_diet_records(user_id, 30)),
                'exercise_count': len(self.db.get_exercise_records(user_id, 30)),
                'medical_count': len(self.db.get_medical_records(user_id, 365))
            }

            self.send_json_response(200, {
                'success': True,
                'stats': stats
            })
        except Exception as e:
            print(f"获取综合统计错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'获取统计数据失败: {str(e)}'
            })

    def handle_get_health_records(self, query_params):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            days = int(query_params.get('days', [30])[0])

            records = self.db.get_user_records(user_id, days)

            self.send_json_response(200, {
                'success': True,
                'records': records
            })
        except Exception as e:
            print(f"获取记录错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'获取记录失败: {str(e)}'
            })

    def handle_get_advanced_stats(self, query_params):
        payload = self.verify_auth_token()
        if not payload:
            self.send_json_response(401, {
                'success': False,
                'message': '未授权访问'
            })
            return

        try:
            user_id = payload['user_id']
            stats = self.db.get_advanced_stats(user_id)

            self.send_json_response(200, {
                'success': True,
                'stats': stats
            })
        except Exception as e:
            print(f"获取高级统计错误: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': f'获取统计数据失败: {str(e)}'
            })


# ========== 主程序 ==========
def main():
    print("=" * 60)
    print("个人健康管理系统")
    print("=" * 60)
    # print("修复问题总结：")
    # print("1. ✅ 图表显示修复 - 血压、心率、睡眠图表显示问题")
    # print("2. ✅ BMI功能集成 - 仪表盘BMI显示、BMI图表生成")
    # print("3. ✅ 用户统计增强 - 包含BMI信息的用户统计")
    # print("4. ✅ 前端ID匹配修复 - 确保血压和心率图表能正确加载")
    # print("5. ✅ Unicode编码修复 - 防止服务器崩溃")
    # print("6. ✅ 数据库函数调用 - 集成BMI计算和分类函数")
    # print("7. ✅ 忘记密码功能 - 支持密码重置")
    # print("8. ✅ 综合管理增强 - 运动类型筛选、医疗记录搜索")
    # print("9. ✅ 健康记录删除功能 - 支持删除健康记录")
    # print("10. ✅ 医疗记录类型验证 - 防止无效枚举值错误")
    # print("=" * 60)

    # 检查依赖
    try:
        import psycopg2
        import jwt
        import matplotlib
        print("✅ 依赖检查通过")
    except ImportError as e:
        print(f"❌ 缺少依赖: {e}")
        print("请运行: pip install psycopg2-binary PyJWT matplotlib numpy")
        return

    # 启动服务器
    handler = HealthRequestHandler
    ports_to_try = [PORT, 8001, 8080, 8888]

    for port in ports_to_try:
        try:
            with socketserver.TCPServer(("", port), handler) as httpd:
                print(f"🚀 服务器启动成功!")
                print(f"📡 访问地址: http://localhost:{port}")
                print("=" * 60)
                print("📋 系统功能:")
                print("  1. 用户管理 - 注册、登录、个人资料、忘记密码")
                print("  2. 健康记录 - 体重、血压、心率、睡眠（支持删除）")
                print("  3. BMI功能 - BMI计算、分类、趋势图表")
                print("  4. 图表展示 - 体重、血压、心率、睡眠、BMI图表")
                print("  5. 饮食记录 - 饮食录入、查询、管理")
                print("  6. 运动记录 - 运动记录、统计、类型筛选、汇总分析")
                print("  7. 医疗记录 - 就医记录、用药记录、关键字搜索（支持体检类型）")
                print("  8. 健康报告 - 综合健康报告生成")
                print("=" * 60)
                print("按 Ctrl+C 停止服务器")

                httpd.serve_forever()
                break
        except OSError as e:
            if port == ports_to_try[-1]:
                print(f"❌ 所有端口都已被占用: {ports_to_try}")
                print("请关闭其他程序或手动指定端口")
            else:
                print(f"⚠️  端口 {port} 被占用，尝试端口 {ports_to_try[ports_to_try.index(port) + 1]}...")
        except KeyboardInterrupt:
            print("\n🛑 服务器已停止")
            break
        except Exception as e:
            print(f"❌ 启动服务器失败: {e}")
            traceback.print_exc()
            break


if __name__ == "__main__":
    main()