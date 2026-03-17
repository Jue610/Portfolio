import os
from datetime import datetime, timedelta
from functools import wraps
import jwt
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from config import config
from extensions import db, migrate
from models import *

# 确保静态目录存在
static_dirs = [
    'static/css',
    'static/js',
    'static/images/medicines',
    'static/images/acupoints',
    'static/images/articles'
]

for directory in static_dirs:
    os.makedirs(directory, exist_ok=True)

# 初始化应用
app = Flask(__name__, static_folder='static')
app.config.from_object(config['development'])
CORS(app)

# 初始化数据库
db.init_app(app)
migrate.init_app(app, db)

# 配置静态文件URL
app.config['STATIC_FOLDER'] = 'static'
app.config['MEDIA_FOLDER'] = 'static/images'


# JWT令牌验证装饰器
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None

        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(" ")[1]
            except IndexError:
                return jsonify({'message': 'Bearer token malformed.'}), 401

        if not token:
            return jsonify({'message': 'Token is missing!'}), 401

        try:
            data = jwt.decode(token, app.config['JWT_SECRET_KEY'], algorithms=["HS256"])
            current_user = User.query.get(data['user_id'])
            if not current_user:
                return jsonify({'message': 'User not found!'}), 401
        except jwt.ExpiredSignatureError:
            return jsonify({'message': 'Token has expired!'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'message': 'Invalid token!'}), 401
        except Exception as e:
            app.logger.error(f'Token decode error: {str(e)}')
            return jsonify({'message': 'Token is invalid!'}), 401

        return f(current_user, *args, **kwargs)

    return decorated


# 用户注册
@app.route('/api/register', methods=['POST'])
def register():
    try:
        data = request.get_json()

        # 验证必要字段
        required_fields = ['username', 'password', 'email', 'gender']
        missing_fields = [field for field in required_fields if not data.get(field)]
        if missing_fields:
            return jsonify({'message': f'缺少必要字段: {", ".join(missing_fields)}'}), 400

        # 验证性别
        valid_genders = ['male', 'female', 'unknown']
        if data['gender'] not in valid_genders:
            return jsonify({'message': f'性别必须是: {", ".join(valid_genders)}'}), 400

        # 检查用户是否已存在
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'message': '用户名已存在'}), 409

        if User.query.filter_by(email=data['email']).first():
            return jsonify({'message': '邮箱已被注册'}), 409

        # 创建新用户
        hashed_password = generate_password_hash(data['password'])
        new_user = User(
            username=data['username'],
            password=hashed_password,
            email=data['email'],
            phone=data.get('phone', ''),
            gender=data['gender']
        )

        db.session.add(new_user)
        db.session.commit()

        # 生成JWT令牌
        token = jwt.encode({
            'user_id': new_user.id,
            'username': new_user.username,
            'exp': datetime.utcnow() + timedelta(hours=24)
        }, app.config['JWT_SECRET_KEY'])

        return jsonify({
            'message': '用户注册成功',
            'token': token,
            'user': {
                'id': new_user.id,
                'username': new_user.username,
                'email': new_user.email,
                'phone': new_user.phone,
                'gender': new_user.gender,
                'constitution_type': new_user.constitution_type
            }
        }), 201
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'注册错误: {str(e)}')
        return jsonify({'message': '注册失败', 'error': str(e)}), 500


# 用户登录
@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.get_json()

        if not data or not data.get('username') or not data.get('password'):
            return jsonify({'message': '请输入用户名和密码'}), 400

        user = User.query.filter_by(username=data['username']).first()

        if not user or not check_password_hash(user.password, data['password']):
            return jsonify({'message': '用户名或密码错误'}), 401

        # 生成JWT令牌
        token = jwt.encode({
            'user_id': user.id,
            'username': user.username,
            'exp': datetime.utcnow() + timedelta(hours=24)
        }, app.config['JWT_SECRET_KEY'])

        return jsonify({
            'message': '登录成功',
            'token': token,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'gender': user.gender,
                'constitution_type': user.constitution_type
            }
        }), 200
    except Exception as e:
        app.logger.error(f'登录错误: {str(e)}')
        return jsonify({'message': '登录失败', 'error': str(e)}), 500


# 获取用户信息
@app.route('/api/user', methods=['GET'])
@token_required
def get_user_info(current_user):
    try:
        return jsonify({
            'id': current_user.id,
            'username': current_user.username,
            'email': current_user.email,
            'phone': current_user.phone,
            'gender': current_user.gender,
            'constitution_type': current_user.constitution_type,
            'created_at': current_user.created_at.strftime('%Y-%m-%d %H:%M:%S') if current_user.created_at else None
        }), 200
    except Exception as e:
        app.logger.error(f'获取用户信息错误: {str(e)}')
        return jsonify({'message': '获取用户信息失败', 'error': str(e)}), 500


# 更新用户信息
@app.route('/api/user', methods=['PUT'])
@token_required
def update_user_info(current_user):
    try:
        data = request.get_json()

        if 'username' in data and data['username'] != current_user.username:
            existing_user = User.query.filter_by(username=data['username']).first()
            if existing_user:
                return jsonify({'message': '用户名已存在'}), 409
            current_user.username = data['username']

        if 'email' in data and data['email'] != current_user.email:
            existing_user = User.query.filter_by(email=data['email']).first()
            if existing_user:
                return jsonify({'message': '邮箱已被使用'}), 409
            current_user.email = data['email']

        if 'phone' in data:
            current_user.phone = data['phone']

        if 'gender' in data:
            if data['gender'] not in ['male', 'female', 'unknown']:
                return jsonify({'message': '性别必须是男性、女性或未知'}), 400
            current_user.gender = data['gender']

        if 'constitution_type' in data:
            current_user.constitution_type = data['constitution_type']

        current_user.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify({'message': '用户信息更新成功'}), 200
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'更新用户信息错误: {str(e)}')
        return jsonify({'message': '更新失败', 'error': str(e)}), 500


# 获取中药列表
@app.route('/api/medicines', methods=['GET'])
def get_medicines():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 12, type=int)
        category = request.args.get('category', None)
        search = request.args.get('search', None)

        query = Medicine.query

        if category:
            query = query.filter_by(category=category)

        if search:
            query = query.filter(Medicine.name.like(f'%{search}%'))

        medicines = query.paginate(page=page, per_page=per_page, error_out=False)

        # 构建完整的图片URL
        def get_image_url(url):
            if url:
                if url.startswith('/'):
                    return url
                return f'/static/images/medicines/{url}'
            return '/static/images/default-medicine.jpg'

        return jsonify({
            'medicines': [{
                'id': m.id,
                'name': m.name,
                'pinyin': m.pinyin,
                'category': m.category,
                'taste': m.taste,
                'efficacy': m.efficacy[:100] + '...' if len(m.efficacy) > 100 else m.efficacy,
                'image_url': get_image_url(m.image_url)
            } for m in medicines.items],
            'total': medicines.total,
            'page': medicines.page,
            'per_page': medicines.per_page,
            'pages': medicines.pages
        }), 200
    except Exception as e:
        app.logger.error(f'获取中药列表错误: {str(e)}')
        return jsonify({'message': '获取数据失败', 'error': str(e)}), 500


# 获取单个中药详情
@app.route('/api/medicines/<int:medicine_id>', methods=['GET'])
def get_medicine(medicine_id):
    try:
        medicine = Medicine.query.get_or_404(medicine_id)

        # 构建完整的图片URL
        def get_image_url(url):
            if url:
                if url.startswith('/'):
                    return url
                return f'/static/images/medicines/{url}'
            return '/static/images/default-medicine.jpg'

        return jsonify({
            'id': medicine.id,
            'name': medicine.name,
            'pinyin': medicine.pinyin,
            'alias': medicine.alias,
            'category': medicine.category,
            'taste': medicine.taste,
            'meridian_tropism': medicine.meridian_tropism,
            'efficacy': medicine.efficacy,
            'usage_dosage': medicine.usage_dosage,
            'contraindications': medicine.contraindications,
            'modern_research': medicine.modern_research,
            'image_url': get_image_url(medicine.image_url),
            'created_at': medicine.created_at.strftime('%Y-%m-%d %H:%M:%S') if medicine.created_at else None
        }), 200
    except Exception as e:
        app.logger.error(f'获取中药详情错误: {str(e)}')
        return jsonify({'message': '获取数据失败', 'error': str(e)}), 500


# 获取穴位列表
@app.route('/api/acupoints', methods=['GET'])
def get_acupoints():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 12, type=int)
        search = request.args.get('search', None)

        query = Acupoint.query

        if search:
            query = query.filter(Acupoint.name.like(f'%{search}%'))

        acupoints = query.paginate(page=page, per_page=per_page, error_out=False)

        # 构建完整的图片URL
        def get_image_url(url):
            if url:
                if url.startswith('/'):
                    return url
                return f'/static/images/acupoints/{url}'
            return '/static/images/default-acupoint.jpg'

        return jsonify({
            'acupoints': [{
                'id': a.id,
                'name': a.name,
                'pinyin': a.pinyin,
                'code': a.code,
                'location': a.location[:50] + '...' if len(a.location) > 50 else a.location,
                'indications': a.indications[:100] + '...' if len(a.indications) > 100 else a.indications,
                'image_url': get_image_url(a.image_url)
            } for a in acupoints.items],
            'total': acupoints.total,
            'page': acupoints.page,
            'per_page': acupoints.per_page,
            'pages': acupoints.pages
        }), 200
    except Exception as e:
        app.logger.error(f'获取穴位列表错误: {str(e)}')
        return jsonify({'message': '获取数据失败', 'error': str(e)}), 500


# 获取单个穴位详情
@app.route('/api/acupoints/<int:acupoint_id>', methods=['GET'])
def get_acupoint(acupoint_id):
    try:
        acupoint = Acupoint.query.get_or_404(acupoint_id)

        # 构建完整的图片URL
        def get_image_url(url):
            if url:
                if url.startswith('/'):
                    return url
                return f'/static/images/acupoints/{url}'
            return '/static/images/default-acupoint.jpg'

        return jsonify({
            'id': acupoint.id,
            'name': acupoint.name,
            'pinyin': acupoint.pinyin,
            'code': acupoint.code,
            'location': acupoint.location,
            'indications': acupoint.indications,
            'manipulation': acupoint.manipulation,
            'precautions': acupoint.precautions,
            'image_url': get_image_url(acupoint.image_url),
            'created_at': acupoint.created_at.strftime('%Y-%m-%d %H:%M:%S') if acupoint.created_at else None
        }), 200
    except Exception as e:
        app.logger.error(f'获取穴位详情错误: {str(e)}')
        return jsonify({'message': '获取数据失败', 'error': str(e)}), 500


# 获取文章列表
@app.route('/api/articles', methods=['GET'])
def get_articles():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 9, type=int)
        category = request.args.get('category', None)
        season = request.args.get('season', None)
        search = request.args.get('search', None)
        sort_by = request.args.get('sort_by', 'newest')

        query = Article.query

        if category:
            query = query.filter_by(category=category)

        if season:
            query = query.filter_by(season=season)

        if search:
            query = query.filter(Article.title.like(f'%{search}%') | Article.content.like(f'%{search}%'))

        # 应用排序
        if sort_by == 'popular':
            query = query.order_by(Article.view_count.desc())
        elif sort_by == 'oldest':
            query = query.order_by(Article.created_at.asc())
        else:  # newest
            query = query.order_by(Article.created_at.desc())

        articles = query.paginate(page=page, per_page=per_page, error_out=False)

        return jsonify({
            'articles': [{
                'id': a.id,
                'title': a.title,
                'content': a.content[:200] + '...' if len(a.content) > 200 else a.content,
                'author': a.author,
                'category': a.category,
                'season': a.season,
                'tags': a.tags,
                'view_count': a.view_count,
                'created_at': a.created_at.strftime('%Y-%m-%d %H:%M:%S') if a.created_at else None
            } for a in articles.items],
            'total': articles.total,
            'page': articles.page,
            'per_page': articles.per_page,
            'pages': articles.pages
        }), 200
    except Exception as e:
        app.logger.error(f'获取文章列表错误: {str(e)}')
        return jsonify({'message': '获取数据失败', 'error': str(e)}), 500


# 获取单个文章详情
@app.route('/api/articles/<int:article_id>', methods=['GET'])
def get_article(article_id):
    try:
        article = Article.query.get_or_404(article_id)

        # 增加查看次数
        article.view_count += 1
        db.session.commit()

        return jsonify({
            'id': article.id,
            'title': article.title,
            'content': article.content,
            'author': article.author,
            'category': article.category,
            'season': article.season,
            'tags': article.tags,
            'view_count': article.view_count,
            'created_at': article.created_at.strftime('%Y-%m-%d %H:%M:%S') if article.created_at else None
        }), 200
    except Exception as e:
        app.logger.error(f'获取文章详情错误: {str(e)}')
        return jsonify({'message': '获取数据失败', 'error': str(e)}), 500


# 获取体质测试问题
@app.route('/api/constitution/questions', methods=['GET'])
def get_constitution_questions():
    try:
        # 获取性别参数
        gender = request.args.get('gender', None)

        if not gender or gender not in ['male', 'female']:
            return jsonify({'message': '请提供有效性别参数(male/female)'}), 400

        print(f"获取体质测试问题，性别: {gender}")

        # 根据性别筛选问题：通用问题 + 对应性别的问题
        questions = ConstitutionQuestion.query.filter(
            (ConstitutionQuestion.gender == 'common') |
            (ConstitutionQuestion.gender == gender)
        ).order_by(ConstitutionQuestion.id).all()

        print(f"查询到 {len(questions)} 个问题（性别: {gender}）")

        result = []
        for q in questions:
            # 获取选项
            options = ConstitutionOption.query.filter_by(question_id=q.id).all()

            # 获取该问题对应的所有维度
            dimensions = QuestionDimension.query.filter_by(question_id=q.id).all()

            # 判断是否为平和质问题（用于前端显示计分方式）
            is_pinghe = any(d.dimension == 'pinghe' for d in dimensions)

            question_data = {
                'id': q.id,
                'question': q.question,
                'gender': q.gender,
                'is_pinghe': is_pinghe,  # 前端可以根据这个字段调整显示
                'dimensions': [{
                    'dimension': d.dimension,
                    'weight': d.score_weight
                } for d in dimensions],
                'options': [{
                    'id': o.id,
                    'option_text': o.option_text,
                    'score': o.score
                } for o in options]
            }
            result.append(question_data)

        print(f"返回 {len(result)} 个问题给前端")
        return jsonify({'questions': result}), 200
    except Exception as e:
        print(f"获取体质测试问题错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'message': '获取数据失败', 'error': str(e)}), 500


# 提交体质测试结果
@app.route('/api/constitution/submit', methods=['POST'])
@token_required
def submit_constitution_test(current_user):
    try:
        data = request.get_json()

        if not data or 'answers' not in data:
            return jsonify({'message': '请提供测试答案'}), 400

        # 获取用户性别（优先使用测试时选择的性别，其次使用用户资料中的性别）
        user_gender = data.get('gender', current_user.gender or 'unknown')

        if user_gender not in ['male', 'female']:
            return jsonify({'message': '请先设置性别'}), 400

        # 初始化各维度分数
        scores = {
            'yangxu': 0, 'yinxu': 0, 'qixu': 0,
            'tanshi': 0, 'shire': 0, 'xueyu': 0,
            'tebing': 0, 'qiyu': 0, 'pinghe': 0
        }

        # 记录各维度回答的问题数量（用于计算平均分）
        question_counts = {dim: 0 for dim in scores}

        # 计算各维度分数
        for answer in data['answers']:
            question_id = answer.get('question_id')
            option_id = answer.get('option_id')

            if not question_id or not option_id:
                continue

            # 获取选项
            option = ConstitutionOption.query.get(option_id)
            if not option or option.question_id != question_id:
                continue

            # 获取问题及其维度
            question = ConstitutionQuestion.query.get(question_id)
            if not question:
                continue

            # 检查性别是否匹配（通用问题或对应性别的问题）
            if question.gender not in ['common', user_gender]:
                continue

            # 获取该问题的所有维度
            dimensions = QuestionDimension.query.filter_by(question_id=question_id).all()

            # 为每个维度累加分数
            for dim in dimensions:
                dimension_name = dim.dimension
                if dimension_name in scores:
                    scores[dimension_name] += option.score * dim.score_weight
                    question_counts[dimension_name] += 1

        # 计算转换分数（百分制）
        dimension_standard_counts = {
            'yangxu': 4, 'yinxu': 8, 'qixu': 8, 'tanshi': 8, 'shire': 6,
            'xueyu': 7, 'tebing': 7, 'qiyu': 7, 'pinghe': 8
        }

        converted_scores = {}
        for dimension, total_score in scores.items():
            count = question_counts.get(dimension, 0)
            standard_count = dimension_standard_counts.get(dimension, 1)

            if count > 0:
                # 转换为百分制
                max_possible_score = count * 4  # 每个问题最高4分
                if max_possible_score > 0:
                    raw_percentage = (total_score / max_possible_score) * 100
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
                converted_scores[dimension] = 0

        # 判断体质类型
        is_pinghe = converted_scores['pinghe'] >= 60
        if is_pinghe:
            other_low = all(converted_scores[dim] < 30
                            for dim in ['yangxu', 'yinxu', 'qixu', 'tanshi', 'shire', 'xueyu', 'tebing', 'qiyu'])

            if other_low:
                constitution_type_cn = "平和质"
                constitution_type_en = "pinghe"
            else:
                max_score = max(converted_scores[dim]
                                for dim in ['yangxu', 'yinxu', 'qixu', 'tanshi', 'shire', 'xueyu', 'tebing', 'qiyu'])
                max_types = [k for k, v in converted_scores.items()
                             if v == max_score and k != 'pinghe']
                if len(max_types) > 1:
                    constitution_type_cn = "混合型"
                    constitution_type_en = "mixed"
                else:
                    constitution_type_en = max_types[0]
                    cn_map = {
                        'yangxu': '阳虚质', 'yinxu': '阴虚质', 'qixu': '气虚质',
                        'tanshi': '痰湿质', 'shire': '湿热质', 'xueyu': '血瘀质',
                        'tebing': '特禀质', 'qiyu': '气郁质'
                    }
                    constitution_type_cn = cn_map.get(constitution_type_en, constitution_type_en)
        else:
            max_score = max(converted_scores[dim]
                            for dim in ['yangxu', 'yinxu', 'qixu', 'tanshi', 'shire', 'xueyu', 'tebing', 'qiyu'])

            if max_score < 30:
                constitution_type_cn = "未识别"
                constitution_type_en = "unknown"
            else:
                max_types = [k for k, v in converted_scores.items()
                             if v == max_score and k != 'pinghe']
                if len(max_types) > 1:
                    constitution_type_cn = "混合型"
                    constitution_type_en = "mixed"
                else:
                    constitution_type_en = max_types[0]
                    cn_map = {
                        'yangxu': '阳虚质', 'yinxu': '阴虚质', 'qixu': '气虚质',
                        'tanshi': '痰湿质', 'shire': '湿热质', 'xueyu': '血瘀质',
                        'tebing': '特禀质', 'qiyu': '气郁质'
                    }
                    constitution_type_cn = cn_map.get(constitution_type_en, constitution_type_en)

        # 生成建议
        advice = generate_constitution_advice(constitution_type_cn, converted_scores, user_gender)

        # 保存测试结果
        result = UserConstitutionResult(
            user_id=current_user.id,
            yangxu_score=int(converted_scores['yangxu']),
            yinxu_score=int(converted_scores['yinxu']),
            qixu_score=int(converted_scores['qixu']),
            tanshi_score=int(converted_scores['tanshi']),
            shire_score=int(converted_scores['shire']),
            xueyu_score=int(converted_scores['xueyu']),
            tebing_score=int(converted_scores['tebing']),
            qiyu_score=int(converted_scores['qiyu']),
            pinghe_score=int(converted_scores['pinghe']),
            constitution_type=constitution_type_cn,
            constitution_type_en=constitution_type_en,
            advice=advice
        )

        # 更新用户体质类型
        current_user.constitution_type = constitution_type_cn
        current_user.gender = user_gender  # 确保用户性别已设置

        db.session.add(result)
        db.session.commit()

        return jsonify({
            'message': '体质测试提交成功',
            'result': {
                'scores': converted_scores,
                'constitution_type': constitution_type_cn,
                'constitution_type_en': constitution_type_en,
                'advice': advice,
                'test_date': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
            }
        }), 201
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'提交体质测试错误: {str(e)}')
        return jsonify({'message': '提交失败', 'error': str(e)}), 500


def generate_constitution_advice(constitution_type_cn, scores, user_gender='unknown'):
    """生成体质建议"""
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

    advice = advice_map.get(constitution_type_cn, '请咨询专业中医师获取个性化建议。')

    # 根据性别添加针对性建议
    if user_gender == 'female' and constitution_type_cn in ['血瘀质', '阳虚质', '气郁质']:
        advice += ' 女性尤其需注意经期保健，避免受寒，保持情绪稳定。'
    elif user_gender == 'male' and constitution_type_cn in ['湿热质', '痰湿质']:
        advice += ' 男性应注意控制饮酒，避免暴饮暴食，加强体育锻炼。'

    return advice


# 获取用户体质测试历史
@app.route('/api/constitution/history', methods=['GET'])
@token_required
def get_constitution_history(current_user):
    try:
        results = UserConstitutionResult.query.filter_by(user_id=current_user.id) \
            .order_by(UserConstitutionResult.test_date.desc()).all()

        return jsonify({
            'history': [{
                'id': r.id,
                'test_date': r.test_date.strftime('%Y-%m-%d %H:%M:%S') if r.test_date else None,
                'constitution_type': r.constitution_type,
                'advice': r.advice,
                'scores': {
                    'yangxu': r.yangxu_score,
                    'yinxu': r.yinxu_score,
                    'qixu': r.qixu_score,
                    'tanshi': r.tanshi_score,
                    'shire': r.shire_score,
                    'xueyu': r.xueyu_score,
                    'tebing': r.tebing_score,
                    'qiyu': r.qiyu_score,
                    'pinghe': r.pinghe_score
                }
            } for r in results]
        }), 200
    except Exception as e:
        app.logger.error(f'获取体质测试历史错误: {str(e)}')
        return jsonify({'message': '获取数据失败', 'error': str(e)}), 500


# 获取单个历史测试结果详情
@app.route('/api/constitution/history/<int:result_id>', methods=['GET'])
@token_required
def get_constitution_result_detail(current_user, result_id):
    try:
        result = UserConstitutionResult.query.filter_by(
            id=result_id,
            user_id=current_user.id
        ).first()

        if not result:
            return jsonify({'message': '未找到测试结果或无权访问'}), 404

        return jsonify({
            'id': result.id,
            'test_date': result.test_date.strftime('%Y-%m-%d %H:%M:%S') if result.test_date else None,
            'constitution_type': result.constitution_type,
            'advice': result.advice,
            'scores': {
                'yangxu': result.yangxu_score,
                'yinxu': result.yinxu_score,
                'qixu': result.qixu_score,
                'tanshi': result.tanshi_score,
                'shire': result.shire_score,
                'xueyu': result.xueyu_score,
                'tebing': result.tebing_score,
                'qiyu': result.qiyu_score,
                'pinghe': result.pinghe_score
            }
        }), 200
    except Exception as e:
        app.logger.error(f'获取测试结果详情错误: {str(e)}')
        return jsonify({'message': '获取数据失败', 'error': str(e)}), 500


# 添加养生打卡记录
@app.route('/api/checkin', methods=['POST'])
@token_required
def add_checkin(current_user):
    try:
        data = request.get_json()

        if not data or 'checkin_date' not in data:
            return jsonify({'message': '请提供打卡日期'}), 400

        # 检查是否已打卡
        existing = HealthCheckin.query.filter_by(
            user_id=current_user.id,
            checkin_date=datetime.strptime(data['checkin_date'], '%Y-%m-%d').date()
        ).first()

        if existing:
            return jsonify({'message': '该日期已打卡'}), 409

        checkin = HealthCheckin(
            user_id=current_user.id,
            checkin_date=datetime.strptime(data['checkin_date'], '%Y-%m-%d').date(),
            sleep_quality=data.get('sleep_quality'),
            mood=data.get('mood'),
            energy_level=data.get('energy_level'),
            exercise_minutes=data.get('exercise_minutes'),
            water_intake_ml=data.get('water_intake_ml'),
            tcm_practice=data.get('tcm_practice'),
            notes=data.get('notes')
        )

        db.session.add(checkin)
        db.session.commit()

        return jsonify({
            'message': '打卡成功',
            'checkin': {
                'id': checkin.id,
                'checkin_date': checkin.checkin_date.strftime('%Y-%m-%d') if checkin.checkin_date else None,
                'sleep_quality': checkin.sleep_quality,
                'mood': checkin.mood,
                'notes': checkin.notes
            }
        }), 201
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'添加打卡记录错误: {str(e)}')
        return jsonify({'message': '打卡失败', 'error': str(e)}), 500


# 更新养生打卡记录
@app.route('/api/checkin/<int:checkin_id>', methods=['PUT'])
@token_required
def update_checkin(current_user, checkin_id):
    try:
        data = request.get_json()

        if not data:
            return jsonify({'message': '请提供更新数据'}), 400

        checkin = HealthCheckin.query.filter_by(
            id=checkin_id,
            user_id=current_user.id
        ).first()

        if not checkin:
            return jsonify({'message': '未找到打卡记录或无权访问'}), 404

        # 更新字段
        if 'checkin_date' in data:
            checkin.checkin_date = datetime.strptime(data['checkin_date'], '%Y-%m-%d').date()
        if 'sleep_quality' in data:
            checkin.sleep_quality = data['sleep_quality']
        if 'mood' in data:
            checkin.mood = data['mood']
        if 'energy_level' in data:
            checkin.energy_level = data['energy_level']
        if 'exercise_minutes' in data:
            checkin.exercise_minutes = data['exercise_minutes']
        if 'water_intake_ml' in data:
            checkin.water_intake_ml = data['water_intake_ml']
        if 'tcm_practice' in data:
            checkin.tcm_practice = data['tcm_practice']
        if 'notes' in data:
            checkin.notes = data['notes']

        # 安全地更新 updated_at 字段（如果模型有这个字段）
        if hasattr(checkin, 'updated_at'):
            checkin.updated_at = datetime.utcnow()

        db.session.commit()

        return jsonify({
            'message': '打卡记录更新成功',
            'checkin': {
                'id': checkin.id,
                'checkin_date': checkin.checkin_date.strftime('%Y-%m-%d') if checkin.checkin_date else None,
                'sleep_quality': checkin.sleep_quality,
                'mood': checkin.mood,
                'notes': checkin.notes
            }
        }), 200
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'更新打卡记录错误: {str(e)}')
        return jsonify({'message': '更新失败', 'error': str(e)}), 500


# 获取用户打卡记录 - 修正：安全处理 updated_at 字段
@app.route('/api/checkin', methods=['GET'])
@token_required
def get_checkins(current_user):
    try:
        print(f"获取用户 {current_user.id} 的打卡记录")  # 调试信息

        checkins = HealthCheckin.query.filter_by(user_id=current_user.id) \
            .order_by(HealthCheckin.checkin_date.desc()).all()

        print(f"查询到 {len(checkins)} 条打卡记录")  # 调试信息

        # 确保返回的数据结构正确
        checkins_list = []
        for c in checkins:
            try:
                # 安全地访问 created_at 和 updated_at 字段
                created_at = c.created_at.strftime('%Y-%m-%d %H:%M:%S') if hasattr(c,
                                                                                   'created_at') and c.created_at else None
                updated_at = c.updated_at.strftime('%Y-%m-%d %H:%M:%S') if hasattr(c,
                                                                                   'updated_at') and c.updated_at else None

                checkin_data = {
                    'id': c.id,
                    'checkin_date': c.checkin_date.strftime('%Y-%m-%d') if c.checkin_date else None,
                    'sleep_quality': c.sleep_quality,
                    'mood': c.mood,
                    'energy_level': c.energy_level,
                    'exercise_minutes': c.exercise_minutes,
                    'water_intake_ml': c.water_intake_ml,
                    'tcm_practice': c.tcm_practice,
                    'notes': c.notes,
                    'created_at': created_at,
                    'updated_at': updated_at
                }
                checkins_list.append(checkin_data)
            except Exception as e:
                print(f"处理打卡记录 {c.id} 时出错: {str(e)}")
                # 跳过这条记录，继续处理其他记录
                continue

        return jsonify({
            'checkins': checkins_list,
            'count': len(checkins_list)
        }), 200
    except Exception as e:
        print(f"获取打卡记录错误: {str(e)}")  # 调试信息
        app.logger.error(f'获取打卡记录错误: {str(e)}')
        return jsonify({'message': '获取数据失败', 'error': str(e)}), 500


# 获取打卡统计 - 修正：添加详细的错误处理
@app.route('/api/checkin/stats', methods=['GET'])
@token_required
def get_checkin_stats(current_user):
    try:
        print(f"获取用户 {current_user.id} 的打卡统计")  # 调试信息

        # 获取最近30天的打卡数据
        thirty_days_ago = datetime.now() - timedelta(days=30)

        checkins = HealthCheckin.query.filter(
            HealthCheckin.user_id == current_user.id,
            HealthCheckin.checkin_date >= thirty_days_ago.date()
        ).all()

        print(f"查询到最近30天 {len(checkins)} 条打卡记录")  # 调试信息

        # 计算统计数据
        total_checkins = len(checkins)

        # 睡眠质量映射
        sleep_scores = {'poor': 1, 'fair': 2, 'good': 3, 'excellent': 4}
        mood_scores = {'poor': 1, 'fair': 2, 'good': 3, 'excellent': 4}

        sleep_sum = 0
        mood_sum = 0
        sleep_count = 0
        mood_count = 0
        exercise_sum = 0
        exercise_count = 0
        water_sum = 0
        water_count = 0

        for c in checkins:
            if c.sleep_quality:
                sleep_sum += sleep_scores.get(c.sleep_quality, 0)
                sleep_count += 1

            if c.mood:
                mood_sum += mood_scores.get(c.mood, 0)
                mood_count += 1

            if c.exercise_minutes:
                exercise_sum += c.exercise_minutes
                exercise_count += 1

            if c.water_intake_ml:
                water_sum += c.water_intake_ml
                water_count += 1

        avg_sleep_quality = round(sleep_sum / sleep_count, 2) if sleep_count > 0 else 0
        avg_mood = round(mood_sum / mood_count, 2) if mood_count > 0 else 0
        avg_exercise = round(exercise_sum / exercise_count, 2) if exercise_count > 0 else 0
        avg_water = round(water_sum / water_count, 2) if water_count > 0 else 0

        # 获取最常见的养生实践
        practices = {}
        for c in checkins:
            if c.tcm_practice:
                practices[c.tcm_practice] = practices.get(c.tcm_practice, 0) + 1

        common_practice = max(practices.items(), key=lambda x: x[1])[0] if practices else "无"

        # 将平均分数转换为文本
        sleep_quality_text = {
            1: '较差',
            2: '一般',
            3: '良好',
            4: '很好'
        }

        mood_text = {
            1: '低落',
            2: '一般',
            3: '平静',
            4: '愉快'
        }

        avg_sleep_text = sleep_quality_text.get(round(avg_sleep_quality), '无')
        avg_mood_text = mood_text.get(round(avg_mood), '无')

        return jsonify({
            'total_checkins': total_checkins,
            'avg_sleep_quality': avg_sleep_text,
            'avg_mood': avg_mood_text,
            'avg_exercise_minutes': avg_exercise,
            'avg_water_intake_ml': avg_water,
            'common_practice': common_practice
        }), 200
    except Exception as e:
        print(f"获取打卡统计错误: {str(e)}")  # 调试信息
        app.logger.error(f'获取打卡统计错误: {str(e)}')
        return jsonify({'message': '获取数据失败', 'error': str(e)}), 500


# 添加收藏
@app.route('/api/favorites', methods=['POST'])
@token_required
def add_favorite(current_user):
    try:
        data = request.get_json()

        if not data or 'item_type' not in data or 'item_id' not in data:
            return jsonify({'message': '请提供收藏项类型和ID'}), 400

        # 检查是否已收藏
        existing = Favorite.query.filter_by(
            user_id=current_user.id,
            item_type=data['item_type'],
            item_id=data['item_id']
        ).first()

        if existing:
            return jsonify({'message': '已收藏'}), 409

        favorite = Favorite(
            user_id=current_user.id,
            item_type=data['item_type'],
            item_id=data['item_id']
        )

        db.session.add(favorite)
        db.session.commit()

        return jsonify({'message': '收藏成功'}), 201
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'添加收藏错误: {str(e)}')
        return jsonify({'message': '收藏失败', 'error': str(e)}), 500


# 获取用户收藏
@app.route('/api/favorites', methods=['GET'])
@token_required
def get_favorites(current_user):
    try:
        item_type = request.args.get('item_type', None)

        query = Favorite.query.filter_by(user_id=current_user.id)

        if item_type:
            query = query.filter_by(item_type=item_type)

        favorites = query.order_by(Favorite.created_at.desc()).all()

        # 获取收藏项的详细信息
        favorite_items = []
        for fav in favorites:
            item_info = None

            if fav.item_type == 'medicine':
                medicine = Medicine.query.get(fav.item_id)
                if medicine:
                    item_info = {
                        'type': 'medicine',
                        'id': medicine.id,
                        'favorite_id': fav.id,
                        'name': medicine.name,
                        'pinyin': medicine.pinyin,
                        'category': medicine.category,
                        'efficacy': medicine.efficacy[:100] if medicine.efficacy else '',
                        'created_at': fav.created_at.strftime('%Y-%m-%d %H:%M:%S') if fav.created_at else None
                    }

            elif fav.item_type == 'acupoint':
                acupoint = Acupoint.query.get(fav.item_id)
                if acupoint:
                    item_info = {
                        'type': 'acupoint',
                        'id': acupoint.id,
                        'favorite_id': fav.id,
                        'name': acupoint.name,
                        'pinyin': acupoint.pinyin,
                        'code': acupoint.code,
                        'location': acupoint.location[:100] if acupoint.location else '',
                        'created_at': fav.created_at.strftime('%Y-%m-%d %H:%M:%S') if fav.created_at else None
                    }

            elif fav.item_type == 'article':
                article = Article.query.get(fav.item_id)
                if article:
                    item_info = {
                        'type': 'article',
                        'id': article.id,
                        'favorite_id': fav.id,
                        'title': article.title,
                        'author': article.author,
                        'category': article.category,
                        'content': article.content[:100] if article.content else '',
                        'created_at': fav.created_at.strftime('%Y-%m-%d %H:%M:%S') if fav.created_at else None
                    }

            if item_info:
                favorite_items.append(item_info)

        return jsonify({'favorites': favorite_items}), 200
    except Exception as e:
        app.logger.error(f'获取收藏错误: {str(e)}')
        return jsonify({'message': '获取数据失败', 'error': str(e)}), 500


# 删除收藏
@app.route('/api/favorites/<int:favorite_id>', methods=['DELETE'])
@token_required
def delete_favorite(current_user, favorite_id):
    try:
        favorite = Favorite.query.get_or_404(favorite_id)

        if favorite.user_id != current_user.id:
            return jsonify({'message': '无权删除此收藏'}), 403

        db.session.delete(favorite)
        db.session.commit()
        return jsonify({'message': '收藏已删除'}), 200
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'删除收藏错误: {str(e)}')
        return jsonify({'message': '删除失败', 'error': str(e)}), 500


# 获取首页统计数据
@app.route('/api/home/stats', methods=['GET'])
def get_home_stats():
    try:
        medicine_count = Medicine.query.count()
        acupoint_count = Acupoint.query.count()
        article_count = Article.query.count()
        user_count = User.query.count()

        # 获取热门文章
        popular_articles = Article.query.order_by(Article.view_count.desc()).limit(5).all()

        return jsonify({
            'stats': {
                'medicine_count': medicine_count,
                'acupoint_count': acupoint_count,
                'article_count': article_count,
                'user_count': user_count
            },
            'popular_articles': [{
                'id': a.id,
                'title': a.title,
                'view_count': a.view_count,
                'category': a.category
            } for a in popular_articles]
        }), 200
    except Exception as e:
        app.logger.error(f'获取首页统计错误: {str(e)}')
        # 返回默认值
        return jsonify({
            'stats': {
                'medicine_count': 0,
                'acupoint_count': 0,
                'article_count': 0,
                'user_count': 0
            },
            'popular_articles': []
        }), 200


# 修改密码
@app.route('/api/password/change', methods=['POST'])
@token_required
def change_password(current_user):
    try:
        data = request.get_json()

        if not data or not data.get('current_password') or not data.get('new_password'):
            return jsonify({'message': '请提供当前密码和新密码'}), 400

        if not check_password_hash(current_user.password, data['current_password']):
            return jsonify({'message': '当前密码错误'}), 401

        current_user.password = generate_password_hash(data['new_password'])
        db.session.commit()

        return jsonify({'message': '密码修改成功'}), 200
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'修改密码错误: {str(e)}')
        return jsonify({'message': '修改失败', 'error': str(e)}), 500


# 重置密码（简单版本，仅验证邮箱）
@app.route('/api/password/reset', methods=['POST'])
def reset_password():
    try:
        data = request.get_json()

        if not data or not data.get('email'):
            return jsonify({'message': '请提供邮箱地址'}), 400

        user = User.query.filter_by(email=data['email']).first()

        if not user:
            # 出于安全考虑，我们不告诉用户邮箱是否存在
            return jsonify({'message': '如果该邮箱已注册，我们将发送重置链接'}), 200

        # 在实际应用中，这里应该生成重置令牌并发送邮件
        # 为了简化，我们只返回成功消息
        return jsonify({
            'message': '密码重置链接已发送到您的邮箱，请查收',
            'note': '开发版本：请告知管理员手动重置密码'
        }), 200
    except Exception as e:
        app.logger.error(f'重置密码错误: {str(e)}')
        return jsonify({'message': '重置失败', 'error': str(e)}), 500


# 静态文件路由
@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('static', filename)


# 提供图片文件
@app.route('/images/<path:filename>')
def serve_images(filename):
    return send_from_directory('static/images', filename)


# 前端主页面
@app.route('/')
def index():
    return render_template('index.html')


# 错误处理
@app.errorhandler(404)
def not_found(error):
    return jsonify({'message': '资源未找到'}), 404


@app.errorhandler(500)
def internal_error(error):
    app.logger.error(f'服务器错误: {str(error)}')
    return jsonify({'message': '服务器内部错误'}), 500


# 创建数据库表
def create_tables():
    with app.app_context():
        db.create_all()
        print("数据库表已创建")


# 初始化数据
def init_data():
    with app.app_context():
        # 检查是否有数据
        medicine_count = Medicine.query.count()
        acupoint_count = Acupoint.query.count()
        article_count = Article.query.count()

        print(f"当前数据统计: 中药={medicine_count}, 穴位={acupoint_count}, 文章={article_count}")

        if medicine_count == 0 or acupoint_count == 0 or article_count == 0:
            print("检测到数据为空，建议运行 data.py 导入数据")


if __name__ == '__main__':
    # 创建数据库表
    create_tables()

    # 初始化数据检查
    init_data()

    # 运行应用
    app.run(host='0.0.0.0', port=5000, debug=True)