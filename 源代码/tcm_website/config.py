import os

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    """基本配置"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'tcm-website-secret-key-2023'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-key-tcm-2023'
    DEBUG = False
    # 可以在这里添加其他通用配置


class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True
    # 连接到现有的 tcm_website 数据库
    # 格式：mysql+pymysql://用户名:密码@主机/数据库名?charset=utf8mb4
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:123456@localhost/tcm_website?charset=utf8mb4'

    # 可选的数据库连接池配置
    # SQLALCHEMY_POOL_SIZE = 10  # 连接池大小
    # SQLALCHEMY_MAX_OVERFLOW = 20  # 最大溢出连接数
    # SQLALCHEMY_POOL_RECYCLE = 3600  # 连接回收时间（秒）


class ProductionConfig(Config):
    """生产环境配置"""
    DEBUG = False
    # 生产环境建议使用环境变量
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
                              'mysql+pymysql://username:password@localhost/tcm_website?charset=utf8mb4'


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}