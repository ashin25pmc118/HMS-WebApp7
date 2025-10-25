import os
import secrets
import hashlib
from functools import wraps
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import re
from flask import current_app, flash, redirect, url_for, session
from werkzeug.utils import secure_filename

def role_required(roles):
    """Decorator to require specific roles for route access."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'role' not in session or session['role'] not in roles:
                flash("Access denied.", "error")
                return redirect(url_for('auth.login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def allowed_file(filename):
    """Check if the uploaded file has an allowed extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in current_app.config["ALLOWED_EXTENSIONS"]

def generate_reset_token():
    """Generate a secure random token for password reset."""
    return secrets.token_urlsafe(32)

def send_reset_email(email, reset_token, user_type):
    """Send password reset email to user."""
    try:
        reset_url = url_for('auth.reset_password', token=reset_token, _external=True)

        subject = "Password Reset Request - HMS Portal"
        body = f"""
        Hello,

        You requested a password reset for the HMS Portal ({user_type.title()} account).

        Please click the link below to set a new password:
        {reset_url}

        This link is valid for 1 hour. If you didn't request this, please ignore this email.

        Regards,
        HMS Portal Team
        """

        msg = MIMEMultipart()
        msg['From'] = current_app.config['MAIL_DEFAULT_SENDER']
        msg['To'] = email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        mail_username = current_app.config['MAIL_USERNAME']
        mail_password = current_app.config['MAIL_PASSWORD']

        if mail_username == 'your-email@gmail.com' or not mail_username:
            current_app.logger.info(f"Email simulation for {email}: {subject}")
            print("="*30 + " EMAIL SIMULATION " + "="*30)
            print(f"To: {email}")
            print(f"Subject: {subject}")
            print("Body:")
            print(body)
            print("="*78)
            return True

        server = smtplib.SMTP(current_app.config['MAIL_SERVER'], current_app.config['MAIL_PORT'])
        server.starttls()
        server.login(mail_username, mail_password)
        server.send_message(msg)
        server.quit()
        current_app.logger.info(f"Password reset email successfully sent to {email}")
        return True
    except Exception as e:
        current_app.logger.error(f"Error sending password reset email to {email}: {e}")
        return False

def validate_email_format(email):
    """Basic email format validation."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_password_strength(password):
    """Validate password strength."""
    if len(password) < 6:
        return False, "Password must be at least 6 characters long"
    return True, ""

def save_image(file, folder, filename_prefix=''):
    """Save an uploaded image file with proper security checks."""
    if not file or file.filename == '':
        return None
        
    if not allowed_file(file.filename):
        flash('Invalid file type. Allowed types are png, jpg, jpeg, gif.', 'error')
        return None
        
    # Check file size (5MB limit)
    file.seek(0, 2)
    size = file.tell()
    file.seek(0)
    
    if size > 5 * 1024 * 1024:
        flash('File size must be less than 5MB.', 'error')
        return None
    
    try:
        filename = secure_filename(file.filename)
        if filename_prefix:
            base, ext = os.path.splitext(filename)
            filename = f"{filename_prefix}_{base}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}{ext}"
        else:
            filename = f"{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{filename}"
            
        file_path = os.path.join(current_app.config[folder], filename)
        file.save(file_path)
        return filename
    except Exception as e:
        current_app.logger.error(f"Error saving image: {e}")
        return None

def json_response(success=True, message="", data=None, status_code=200):
    """Standardized JSON response format."""
    from flask import jsonify
    response = {
        "success": success,
        "message": message,
        "data": data or {}
    }
    return jsonify(response), status_code

def handle_db_error(e):
    """Handle database errors consistently."""
    from flask import request
    current_app.logger.error(f"Database error: {str(e)}")
    from app import db
    db.session.rollback()
    flash("A database error occurred. Please try again.", "error")
    return redirect(request.referrer or url_for('main.index'))