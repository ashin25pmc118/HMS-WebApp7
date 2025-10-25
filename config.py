import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'mysql+pymysql://root:@localhost/hms'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'True').lower() == 'true'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER')
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB

    # Upload folders configuration
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    DOCTOR_UPLOAD_FOLDER = os.path.join(BASE_DIR, "app/static/uploads/doctors")
    PATIENT_UPLOAD_FOLDER = os.path.join(BASE_DIR, "app/static/uploads/patients")
    ADMIN_UPLOAD_FOLDER = os.path.join(BASE_DIR, "app/static/uploads/admins")
    HERO_UPLOAD_FOLDER = os.path.join(BASE_DIR, "app/static/img/hero")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}