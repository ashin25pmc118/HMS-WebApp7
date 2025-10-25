import os
import logging
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from config import Config

# Initialize Flask extensions
db = SQLAlchemy()

def create_app(config_class=Config):
    # Determine the base directory of the project (HMS-WebApp7)
    # BASE_DIR should point to HMS-WebApp7
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
    
    # Define the template folder path relative to BASE_DIR
    template_folder_path = os.path.join(BASE_DIR, 'templates')
    static_folder_path = os.path.join(BASE_DIR, 'static') # Also explicitly define static folder

    # Pass the template_folder and static_folder paths to the Flask constructor
    app = Flask(__name__, 
                template_folder=template_folder_path,
                static_folder=static_folder_path)
    
    app.config.from_object(config_class)

    # Initialize extensions with app
    db.init_app(app)

    # Configure logging
    log_file_path = os.path.join(BASE_DIR, 'hms.log') # Ensure log file is in root
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s %(name)s %(message)s',
        handlers=[
            logging.FileHandler(log_file_path),
            logging.StreamHandler()
        ]
    )
    
    # Update upload folder paths to be relative to BASE_DIR
    # Make sure paths in config.py are also correct relative to the *project root*
    # (The original config.py seemed okay as BASE_DIR was calculated from there,
    # but explicitly defining them relative to the project root here is safer)
    
    # --- Check and potentially update paths from Config ---
    # Example: If config uses BASE_DIR defined *within config.py*, 
    # the paths might point inside 'app'. Recalculate if needed.
    
    # Let's assume config.py paths are relative to the project root (HMS-WebApp7)
    # If not, adjust the paths in config.py accordingly.
    
    # Create upload directories using paths from config
    for folder_key in ['DOCTOR_UPLOAD_FOLDER', 
                       'PATIENT_UPLOAD_FOLDER', 
                       'ADMIN_UPLOAD_FOLDER', 
                       'HERO_UPLOAD_FOLDER']:
        folder_path = app.config.get(folder_key)
        if folder_path and not os.path.exists(folder_path):
             try:
                 os.makedirs(folder_path)
                 app.logger.info(f"Created directory: {folder_path}")
             except OSError as e:
                 app.logger.error(f"Error creating directory {folder_path}: {e}")
        elif not folder_path:
             app.logger.warning(f"Config key {folder_key} not found or is None.")


    # Register blueprints
    from app.routes import main, auth, patient, doctor, admin
    app.register_blueprint(main.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(patient.bp)
    app.register_blueprint(doctor.bp)
    app.register_blueprint(admin.bp)

    # Create database tables
    with app.app_context():
        try:
            db.create_all()
            app.logger.info("Database tables created successfully")
        except Exception as e:
             app.logger.error(f"Error creating database tables: {e}")


    return app
