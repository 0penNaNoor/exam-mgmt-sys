import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent if (BASE_DIR.parent / 'frontend').exists() else BASE_DIR

load_dotenv(PROJECT_ROOT / '.env')
load_dotenv(BASE_DIR / '.env')

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'exam-portal-secret-key-2026')
    BASE_DIR = BASE_DIR
    PROJECT_ROOT = PROJECT_ROOT

    INSTANCE_DIR = PROJECT_ROOT / 'instance'
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)

    EXPORT_DIR = PROJECT_ROOT / 'exports'
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    db_path = (INSTANCE_DIR / 'exam_portal.db').resolve()
    raw_db_url = os.getenv('DATABASE_URL', '')
    if raw_db_url and raw_db_url.startswith('sqlite:///') and not raw_db_url.startswith('sqlite:///:memory:'):
        rel_part = raw_db_url.replace('sqlite:///', '')
        if ':' not in rel_part:
            resolved_p = (PROJECT_ROOT / rel_part).resolve()
            resolved_p.parent.mkdir(parents=True, exist_ok=True)
            SQLALCHEMY_DATABASE_URI = f"sqlite:///{resolved_p.as_posix()}"
        else:
            SQLALCHEMY_DATABASE_URI = raw_db_url
    elif raw_db_url:
        SQLALCHEMY_DATABASE_URI = raw_db_url
    else:
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_path.as_posix()}"

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')

    CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/1')

    ADMIN_NAME = os.getenv('ADMIN_NAME', 'System Administrator')
    ADMIN_EMAIL = os.getenv('ADMIN_EMAIL', 'admin@examportal.com')
    ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'admin123')

    MAIL_SERVER = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.getenv('MAIL_PORT', 587))
    MAIL_USE_TLS = os.getenv('MAIL_USE_TLS', 'True').lower() in ['true', '1', 'yes']
    MAIL_USERNAME = os.getenv('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.getenv('MAIL_PASSWORD', '')
    MAIL_DEFAULT_SENDER = os.getenv('MAIL_DEFAULT_SENDER', 'noreply.examportal@gmail.com')

    CACHE_DEFAULT_TIMEOUT = 300

from sqlalchemy.pool import StaticPool

class DevelopmentConfig(Config):
    DEBUG = True

class TestingConfig(Config):
    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {
        "connect_args": {"check_same_thread": False},
        "poolclass": StaticPool
    }
    CELERY_TASK_ALWAYS_EAGER = True
    CELERY_TASK_EAGER_PROPAGATES = True
    REDIS_URL = None

