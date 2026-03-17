from datetime import datetime
from extensions import db  # 从统一的 extensions 导入

# 不需要在这里创建新的SQLAlchemy实例

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    gender = db.Column(db.String(10), default='unknown')
    avatar = db.Column(db.String(200))
    constitution_type = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    checkins = db.relationship('HealthCheckin', backref='user', lazy=True)
    favorites = db.relationship('Favorite', backref='user', lazy=True)
    constitution_results = db.relationship('UserConstitutionResult', backref='user', lazy=True)

    def __repr__(self):
        return f'<User {self.username}>'



class Medicine(db.Model):
    __tablename__ = 'medicines'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    pinyin = db.Column(db.String(100))
    alias = db.Column(db.String(200))
    category = db.Column(db.String(50))
    taste = db.Column(db.String(100))
    meridian_tropism = db.Column(db.String(100))
    efficacy = db.Column(db.Text, nullable=False)
    usage_dosage = db.Column(db.Text)
    contraindications = db.Column(db.Text)
    modern_research = db.Column(db.Text)
    image_url = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Medicine {self.name}>'


class Acupoint(db.Model):
    __tablename__ = 'acupoints'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    pinyin = db.Column(db.String(100))
    code = db.Column(db.String(20))
    location = db.Column(db.Text, nullable=False)
    indications = db.Column(db.Text, nullable=False)
    manipulation = db.Column(db.Text)
    precautions = db.Column(db.Text)
    image_url = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Acupoint {self.name}>'


class Article(db.Model):
    __tablename__ = 'articles'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    author = db.Column(db.String(100))
    category = db.Column(db.String(50), default='knowledge')  # expert, seasonal, knowledge
    season = db.Column(db.String(20))  # spring, summer, autumn, winter
    tags = db.Column(db.String(200))
    view_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Article {self.title}>'


class HealthCheckin(db.Model):
    __tablename__ = 'health_checkins'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    checkin_date = db.Column(db.Date, nullable=False)
    sleep_quality = db.Column(db.String(20))  # poor, fair, good, excellent
    mood = db.Column(db.String(20))  # poor, fair, good, excellent
    energy_level = db.Column(db.String(20))  # low, medium, high
    exercise_minutes = db.Column(db.Integer)
    water_intake_ml = db.Column(db.Integer)
    tcm_practice = db.Column(db.String(100))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<HealthCheckin {self.checkin_date}>'


class Favorite(db.Model):
    __tablename__ = 'favorites'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    item_type = db.Column(db.String(20), nullable=False)  # medicine, acupoint, article
    item_id = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'item_type', 'item_id', name='unique_favorite'),
    )

    def __repr__(self):
        return f'<Favorite {self.item_type}:{self.item_id}>'


class ConstitutionQuestion(db.Model):
    __tablename__ = 'constitution_questions'

    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.Text, nullable=False)
    gender = db.Column(db.String(10), default='common')  # common, male, female
    # question_type = db.Column(db.String(20))  # 暂时注释掉，等数据导入成功后再添加
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # 选项关系
    options = db.relationship('ConstitutionOption', backref='question', lazy=True)
    # 体质维度关系
    dimensions = db.relationship('QuestionDimension', backref='question', lazy=True)

    def __repr__(self):
        return f'<ConstitutionQuestion {self.id}: {self.question[:30]}...>'


class QuestionDimension(db.Model):
    """问题与体质维度的关联表"""
    __tablename__ = 'question_dimensions'

    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey('constitution_questions.id'), nullable=False)
    dimension = db.Column(db.String(20), nullable=False)  # yangxu, yinxu, qixu, etc.
    score_weight = db.Column(db.Float, default=1.0)  # 该维度下的权重

    def __repr__(self):
        return f'<QuestionDimension question:{self.question_id}->{self.dimension}>'


class ConstitutionOption(db.Model):
    __tablename__ = 'constitution_options'

    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey('constitution_questions.id'), nullable=False)
    option_text = db.Column(db.String(200), nullable=False)
    score = db.Column(db.Integer, nullable=False)  # 0-4分
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<ConstitutionOption {self.id}: {self.option_text[:20]}...>'


class UserConstitutionResult(db.Model):
    __tablename__ = 'user_constitution_results'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    yangxu_score = db.Column(db.Integer, default=0)
    yinxu_score = db.Column(db.Integer, default=0)
    qixu_score = db.Column(db.Integer, default=0)
    tanshi_score = db.Column(db.Integer, default=0)
    shire_score = db.Column(db.Integer, default=0)
    xueyu_score = db.Column(db.Integer, default=0)
    tebing_score = db.Column(db.Integer, default=0)
    qiyu_score = db.Column(db.Integer, default=0)
    pinghe_score = db.Column(db.Integer, default=0)
    constitution_type = db.Column(db.String(50))
    constitution_type_en = db.Column(db.String(50))
    advice = db.Column(db.Text)
    test_date = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<UserConstitutionResult {self.constitution_type}>'