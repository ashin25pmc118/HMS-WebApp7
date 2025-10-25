import os
import secrets
import hashlib
import logging
from datetime import datetime, date as dt_date, timedelta
from functools import wraps
from flask import (Flask, flash, jsonify, redirect, render_template, request,
                   session, url_for, abort)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from sqlalchemy import or_, func

# ==============================================================================
# APP CONFIGURATION
# ==============================================================================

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

app = Flask(__name__)
app.config.from_object(Config)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s %(message)s',
    handlers=[
        logging.FileHandler('hms.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Define upload folders and allowed extensions
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DOCTOR_UPLOAD_FOLDER = os.path.join(BASE_DIR, "static/uploads/doctors")
PATIENT_UPLOAD_FOLDER = os.path.join(BASE_DIR, "static/uploads/patients")
ADMIN_UPLOAD_FOLDER = os.path.join(BASE_DIR, "static/uploads/admins")
HERO_UPLOAD_FOLDER = os.path.join(BASE_DIR, "static/img/hero")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
app.config["DOCTOR_UPLOAD_FOLDER"] = DOCTOR_UPLOAD_FOLDER
app.config["PATIENT_UPLOAD_FOLDER"] = PATIENT_UPLOAD_FOLDER
app.config["ADMIN_UPLOAD_FOLDER"] = ADMIN_UPLOAD_FOLDER
app.config["HERO_UPLOAD_FOLDER"] = HERO_UPLOAD_FOLDER

db = SQLAlchemy(app)

# ==============================================================================
# HELPER FUNCTIONS & DECORATORS
# ==============================================================================

def role_required(roles):
    """Decorator to require specific roles for route access."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'role' not in session or session['role'] not in roles:
                flash("Access denied.", "error")
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def handle_db_error(e):
    """Handle database errors consistently."""
    logger.error(f"Database error: {str(e)}")
    db.session.rollback()
    flash("A database error occurred. Please try again.", "error")
    return redirect(request.referrer or url_for('index'))

def json_response(success=True, message="", data=None, status_code=200):
    """Standardized JSON response format."""
    response = {
        "success": success,
        "message": message,
        "data": data or {}
    }
    return jsonify(response), status_code

def allowed_file(filename):
    """Check if the uploaded file has an allowed extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def generate_reset_token():
    """Generate a secure random token for password reset."""
    return secrets.token_urlsafe(32)

def send_reset_email(email, reset_token, user_type):
    """Send password reset email to user."""
    try:
        reset_url = url_for('reset_password', token=reset_token, _external=True)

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
        msg['From'] = app.config['MAIL_DEFAULT_SENDER']
        msg['To'] = email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        mail_username = app.config['MAIL_USERNAME']
        mail_password = app.config['MAIL_PASSWORD']

        if mail_username == 'your-email@gmail.com' or not mail_username:
            logger.info(f"Email simulation for {email}: {subject}")
            print("="*30 + " EMAIL SIMULATION " + "="*30)
            print(f"To: {email}")
            print(f"Subject: {subject}")
            print("Body:")
            print(body)
            print("="*78)
            return True

        server = smtplib.SMTP(app.config['MAIL_SERVER'], app.config['MAIL_PORT'])
        server.starttls()
        server.login(mail_username, mail_password)
        server.send_message(msg)
        server.quit()
        logger.info(f"Password reset email successfully sent to {email}")
        return True
    except Exception as e:
        logger.error(f"Error sending password reset email to {email}: {e}")
        return False

def get_hero_images():
    """Get all hero images ordered by display order."""
    return HeroImage.query.order_by(HeroImage.display_order.asc(), HeroImage.uploaded_at.desc()).all()

def get_active_hero_images():
    """Get all active hero images ordered by display order."""
    return HeroImage.query.filter_by(is_active=True).order_by(HeroImage.display_order.asc()).all()

def get_default_hero_url():
    """Get the default hero image URL."""
    return url_for('static', filename='img/default-hero.jpg')

def get_current_hero_images():
    """Get all active hero images for the slider."""
    active_images = get_active_hero_images()
    if active_images:
        return [img.url for img in active_images]
    return [get_default_hero_url()]

def validate_email_format(email):
    """Basic email format validation."""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_password_strength(password):
    """Validate password strength."""
    if len(password) < 6:
        return False, "Password must be at least 6 characters long"
    return True, ""

# ==============================================================================
# DATABASE MODELS
# ==============================================================================

class Patient(db.Model):
    __tablename__ = "Patients"
    patient_id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=True)
    gender = db.Column(db.String(10))
    contact_number = db.Column(db.String(15), nullable=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    address = db.Column(db.Text)
    emergency_contact_name = db.Column(db.String(100))
    emergency_contact_number = db.Column(db.String(15))
    registration_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    photo_filename = db.Column(db.String(255), nullable=True)
    appointments = db.relationship("Appointment", back_populates="patient", cascade="all, delete-orphan")

class Specialty(db.Model):
    __tablename__ = "Specialties"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    doctors = db.relationship("Doctor", back_populates="specialty")

class Doctor(db.Model):
    __tablename__ = "Doctors"
    doctor_id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    contact_number = db.Column(db.String(20))
    specialty_id = db.Column(db.Integer, db.ForeignKey("Specialties.id"), nullable=True)
    specialty = db.relationship("Specialty", back_populates="doctors")
    department = db.Column(db.String(100), nullable=True)
    experience = db.Column(db.String(50))
    qualification = db.Column(db.String(255))
    schedule = db.Column(db.String(255))
    biography = db.Column(db.Text)
    photo_filename = db.Column(db.String(255), nullable=True)
    date_added = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    appointments = db.relationship("Appointment", back_populates="doctor", cascade="all, delete-orphan")

class Administrator(db.Model):
    __tablename__ = "Administrator"
    admin_id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    first_name = db.Column(db.String(50), nullable=True)
    last_name = db.Column(db.String(50), nullable=True)
    full_name = db.Column(db.String(100))
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default="admin")
    photo_filename = db.Column(db.String(255), nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Appointment(db.Model):
    __tablename__ = "Appointments"
    appointment_id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("Patients.patient_id"))
    doctor_id = db.Column(db.Integer, db.ForeignKey("Doctors.doctor_id"))
    date = db.Column(db.Date)
    start_time = db.Column(db.Time)
    end_time = db.Column(db.Time)
    status = db.Column(db.String(20), default="scheduled")
    session_type = db.Column(db.String(100), default="Consultation")
    doctor_notes = db.Column(db.Text)
    patient = db.relationship("Patient", back_populates="appointments")
    doctor = db.relationship("Doctor", back_populates="appointments")

class PasswordReset(db.Model):
    __tablename__ = "PasswordResets"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), nullable=False)
    token = db.Column(db.String(255), unique=True, nullable=False)
    user_type = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, default=False)

class Transaction(db.Model):
    __tablename__ = "Transactions"
    transaction_id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("Appointments.appointment_id"))
    amount = db.Column(db.Float)
    date = db.Column(db.Date, default=dt_date.today)
    status = db.Column(db.String(50))

class HeroImage(db.Model):
    __tablename__ = "HeroImages"
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False, unique=True)
    alt_text = db.Column(db.String(255), nullable=True)
    display_order = db.Column(db.Integer, default=0)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)  # Changed to default True

    # Helper property to get the full URL
    @property
    def url(self):
        return url_for('static', filename=f'img/hero/{self.filename}')

# ==============================================================================
# AUTHENTICATION & CORE ROUTES
# ==============================================================================

@app.route("/")
def index():
    try:
        all_doctors = Doctor.query.all()
        hero_images = get_hero_images()
        current_hero_urls = get_current_hero_images()  # Now returns list of URLs
        return render_template("homepage.html", 
                             doctors=all_doctors, 
                             hero_image_urls=current_hero_urls,  # Changed parameter name
                             hero_images=hero_images)
    except Exception as e:
        logger.error(f"Error loading homepage: {e}")
        return render_template("homepage.html", 
                             doctors=[], 
                             hero_image_urls=[get_default_hero_url()], 
                             hero_images=[])

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.", "error")
            return redirect(url_for("login"))

        # Check patient
        patient = Patient.query.filter_by(email=email).first()
        if patient and patient.password == password:
            session["user_id"] = patient.patient_id
            session["user_name"] = f"{patient.first_name} {patient.last_name}"
            session["role"] = "patient"
            flash("Patient logged in successfully!", "success")
            return redirect(url_for("dashboard"))

        # Check doctor
        doctor = Doctor.query.filter_by(email=email).first()
        if doctor and doctor.password == password:
            session["user_id"] = doctor.doctor_id
            session["user_name"] = f"{doctor.first_name} {doctor.last_name}"
            session["role"] = "doctor"
            flash("Doctor logged in successfully!", "success")
            return redirect(url_for("doctor_dashboard"))

        # Check admin
        admin = Administrator.query.filter_by(email=email).first()
        if admin and admin.password == password:
            session["user_id"] = admin.admin_id
            session["user_name"] = admin.full_name or f"{admin.first_name} {admin.last_name}" if admin.first_name else "Administrator"
            session["role"] = "admin"
            flash("Admin logged in successfully!", "success")
            return redirect(url_for("admin_dashboard"))

        flash("Invalid email or password.", "error")
        return redirect(url_for("login"))

    return render_template("login.html")

@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        data = request.get_json()
        email = data.get('email', '').strip()
        user_type = data.get('user_type')
        
        if user_type not in ['patient', 'doctor']:
            return json_response(False, "Invalid user type", status_code=400)
        
        if not validate_email_format(email):
            return json_response(False, "Invalid email format", status_code=400)
        
        if user_type == 'patient':
            user = Patient.query.filter_by(email=email).first()
        else:
            user = Doctor.query.filter_by(email=email).first()
        
        if not user:
            return json_response(False, "No account found with this email address", status_code=404)
        
        reset_token = generate_reset_token()
        
        reset_record = PasswordReset(
            email=email,
            token=reset_token,
            user_type=user_type,
            expires_at=datetime.utcnow() + timedelta(hours=1)
        )
        
        try:
            db.session.add(reset_record)
            db.session.commit()
            
            if send_reset_email(email, reset_token, user_type):
                return json_response(True, "Password reset instructions sent to your email")
            else:
                return json_response(False, "Failed to send email. Please try again.", status_code=500)
                
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error in forgot_password: {e}")
            return json_response(False, "An error occurred. Please try again.", status_code=500)
    
    return render_template("reset_password.html")

@app.route("/reset_password/<token>", methods=["GET", "POST"])
def reset_password(token):
    reset_record = PasswordReset.query.filter_by(token=token, used=False).first()
    
    if not reset_record:
        flash("Invalid or expired reset token.", "error")
        return redirect(url_for('login'))
    
    if reset_record.expires_at < datetime.utcnow():
        flash("Reset token has expired.", "error")
        return redirect(url_for('login'))
    
    if request.method == "POST":
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if new_password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("reset_password.html", token=token)
        
        is_valid, msg = validate_password_strength(new_password)
        if not is_valid:
            flash(msg, "error")
            return render_template("reset_password.html", token=token)
        
        try:
            if reset_record.user_type == 'patient':
                user = Patient.query.filter_by(email=reset_record.email).first()
            else:
                user = Doctor.query.filter_by(email=reset_record.email).first()
            
            if user:
                user.password = new_password
                reset_record.used = True
                db.session.commit()
                flash("Password reset successfully! You can now login with your new password.", "success")
                return redirect(url_for('login'))
            else:
                flash("User not found.", "error")
                
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error resetting password: {e}")
            flash("An error occurred while resetting password.", "error")
    
    return render_template("reset_password.html", token=token)

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for('index'))

# ==============================================================================
# PATIENT ROUTES
# ==============================================================================

@app.route("/register_patient", methods=["GET", "POST"])
def register_patient():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password")
        confirm_password = request.form.get("confirmpassword")

        if not validate_email_format(email):
            return render_template("registerpatient.html", error="Invalid email format.")

        if password != confirm_password:
            return render_template("registerpatient.html", error="Passwords do not match.")

        is_valid, msg = validate_password_strength(password)
        if not is_valid:
            return render_template("registerpatient.html", error=msg)

        if Patient.query.filter_by(email=email).first():
            return render_template("registerpatient.html", error="Email already registered.")

        dob_str = request.form.get("dob")
        if not dob_str:
            return render_template("registerpatient.html", error="Date of birth is required.")

        try:
            dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
            if dob >= dt_date.today():
                return render_template("registerpatient.html", error="Date of birth must be in the past.")
        except ValueError:
            return render_template("registerpatient.html", error="Invalid date format for Date of Birth.")

        photo_filename = None
        if "profile-pic" in request.files:
            file = request.files["profile-pic"]
            if file and file.filename != "" and allowed_file(file.filename):
                filename = secure_filename(f"{email}_{file.filename}")
                file_path = os.path.join(app.config["PATIENT_UPLOAD_FOLDER"], filename)
                try:
                    file.save(file_path)
                    photo_filename = filename
                except Exception as e:
                    logger.error(f"Error saving patient photo: {e}")

        try:
            new_patient = Patient(
                first_name=request.form.get("first-name", "").strip(),
                last_name=request.form.get("last-name", "").strip(),
                date_of_birth=dob,
                gender=request.form.get("gender"),
                contact_number=request.form.get("mobile", "").strip(),
                email=email,
                password=password,
                address=request.form.get("address", "").strip(),
                emergency_contact_name=request.form.get("emergency_contact_name", "").strip(),
                emergency_contact_number=request.form.get("emergency_contact_number", "").strip(),
                photo_filename=photo_filename,
            )
            db.session.add(new_patient)
            db.session.commit()
            flash("Registration successful! You can now log in.", "success")
            return redirect(url_for("login"))
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error registering patient: {e}")
            return render_template("registerpatient.html", error=f"An error occurred during registration: {e}")

    return render_template("registerpatient.html")

@app.route("/dashboard")
@role_required(['patient'])
def dashboard():
    try:
        patient_id = session.get("user_id")
        patient = Patient.query.get(patient_id)
        if not patient:
            flash("Patient not found. Please log in again.", "error")
            return redirect(url_for("logout"))

        all_doctors = Doctor.query.all()
        my_appointments = Appointment.query.filter_by(patient_id=patient_id).order_by(Appointment.date.desc()).all()

        today = dt_date.today()
        my_appointments_today = [appt for appt in my_appointments if appt.date == today]

        doctor_ids = {appt.doctor_id for appt in my_appointments}
        my_doctors = Doctor.query.filter(Doctor.doctor_id.in_(doctor_ids)).all()

        return render_template(
            "patient_dashboard.html",
            user_name=session.get("user_name"),
            patient=patient,
            all_doctors=all_doctors,
            my_appointments=my_appointments,
            my_appointments_today=my_appointments_today,
            my_doctors=my_doctors,
            my_prescriptions=[],
        )
    except Exception as e:
        logger.error(f"Error loading patient dashboard: {e}")
        return handle_db_error(e)

@app.route("/book_appointment", methods=["POST"])
@role_required(['patient'])
def book_appointment():
    try:
        patient_id = session["user_id"]
        doctor_id = request.form.get("doctor_id")
        date_str = request.form.get("date")
        time_str = request.form.get("start_time")

        if not all([doctor_id, date_str, time_str]):
            flash("Please fill all required fields.", "error")
            return redirect(url_for("dashboard"))

        appointment_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        if appointment_date < dt_date.today():
            flash("Cannot book appointments in the past.", "error")
            return redirect(url_for("dashboard"))

        start_time = datetime.strptime(time_str, "%H:%M").time()

        new_appointment = Appointment(
            patient_id=patient_id,
            doctor_id=doctor_id,
            date=appointment_date,
            start_time=start_time,
            status="scheduled",
        )
        db.session.add(new_appointment)
        db.session.commit()
        flash("Your appointment has been booked successfully!", "success")
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error booking appointment: {e}")
        flash(f"An error occurred while booking your appointment: {e}", "error")

    return redirect(url_for("dashboard"))

# ==============================================================================
# DOCTOR ROUTES
# ==============================================================================

@app.route("/doctor_dashboard")
@role_required(['doctor'])
def doctor_dashboard():
    try:
        doctor_id = session.get("user_id")
        doctor = Doctor.query.get(doctor_id)
        if not doctor:
            flash("Doctor not found.", "error")
            return redirect(url_for("logout"))
        
        upcoming_appointments = (
            Appointment.query.filter_by(doctor_id=doctor_id)
            .filter(Appointment.status.in_(['scheduled', 'inprogress']))
            .order_by(Appointment.date.asc(), Appointment.start_time.asc())
            .all()
        )
        
        today = dt_date.today()
        my_appointments_today = [appt for appt in upcoming_appointments if appt.date == today]
        
        completed_appointments = (
            Appointment.query.filter_by(doctor_id=doctor_id)
            .filter(Appointment.status == 'completed')
            .order_by(Appointment.date.desc())
            .limit(10)
            .all()
        )
        
        patient_ids = {appt.patient_id for appt in upcoming_appointments + completed_appointments}
        my_patients = Patient.query.filter(Patient.patient_id.in_(patient_ids)).all()

        return render_template(
            "doctor_dashboard.html", 
            user_name=session.get("user_name"), 
            doctor=doctor,
            my_appointments=upcoming_appointments,
            my_appointments_today=my_appointments_today,
            completed_appointments=completed_appointments,
            my_patients=my_patients,
            today_date=today
        )
    except Exception as e:
        logger.error(f"Error loading doctor dashboard: {e}")
        return handle_db_error(e)

@app.route('/doctor/appointment/<int:appointment_id>/details')
@role_required(['doctor'])
def get_appointment_details(appointment_id):
    try:
        appointment = Appointment.query.get_or_404(appointment_id)
        
        if appointment.doctor_id != session['user_id']:
            return json_response(False, "Access denied", status_code=403)
        
        patient_age = None
        if appointment.patient.date_of_birth:
            today = dt_date.today()
            patient_age = today.year - appointment.patient.date_of_birth.year - (
                (today.month, today.day) < (appointment.patient.date_of_birth.month, appointment.patient.date_of_birth.day)
            )
        
        appointment_data = {
            'patient_first_name': appointment.patient.first_name,
            'patient_last_name': appointment.patient.last_name,
            'patient_dob': appointment.patient.date_of_birth.isoformat() if appointment.patient.date_of_birth else None,
            'patient_age': patient_age,
            'patient_gender': appointment.patient.gender,
            'patient_contact': appointment.patient.contact_number,
            'patient_email': appointment.patient.email,
            'date': appointment.date.isoformat(),
            'start_time': appointment.start_time.strftime('%H:%M:%S') if appointment.start_time else None,
            'session_type': appointment.session_type,
            'status': appointment.status,
            'doctor_notes': appointment.doctor_notes
        }
        
        return json_response(True, "Appointment details retrieved", appointment_data)
    except Exception as e:
        logger.error(f"Error getting appointment details: {e}")
        return json_response(False, "Error retrieving appointment details", status_code=500)

@app.route('/doctor/appointment/<int:appointment_id>/complete', methods=['POST'])
@role_required(['doctor'])
def complete_appointment(appointment_id):
    try:
        appointment = Appointment.query.get_or_404(appointment_id)
        
        if appointment.doctor_id != session['user_id']:
            return json_response(False, "Access denied", status_code=403)
        
        appointment.status = 'completed'
        db.session.commit()
        return json_response(True, "Appointment marked as completed")
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error completing appointment: {e}")
        return json_response(False, str(e), status_code=500)

@app.route('/doctor/appointment/<int:appointment_id>/notes', methods=['POST'])
@role_required(['doctor'])
def save_appointment_notes(appointment_id):
    try:
        appointment = Appointment.query.get_or_404(appointment_id)
        
        if appointment.doctor_id != session['user_id']:
            return json_response(False, "Access denied", status_code=403)
        
        data = request.get_json()
        if not data:
            return json_response(False, "No data provided", status_code=400)
            
        appointment.doctor_notes = data.get('notes', '')
        db.session.commit()
        return json_response(True, "Notes saved successfully")
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error saving appointment notes: {e}")
        return json_response(False, str(e), status_code=500)

@app.route('/doctor/appointment/<int:appointment_id>/cancel', methods=['POST'])
@role_required(['doctor'])
def cancel_appointment(appointment_id):
    try:
        appointment = Appointment.query.get_or_404(appointment_id)
        
        if appointment.doctor_id != session['user_id']:
            return json_response(False, "Access denied", status_code=403)
        
        appointment.status = 'cancelled'
        db.session.commit()
        return json_response(True, "Appointment cancelled successfully")
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error cancelling appointment: {e}")
        return json_response(False, str(e), status_code=500)

# ==============================================================================
# ADMIN ROUTES
# ==============================================================================

@app.route("/admin_dashboard")
@role_required(['admin'])
def admin_dashboard():
    try:
        admin_id = session.get('user_id')
        admin = Administrator.query.get(admin_id)

        all_patients = Patient.query.all()
        all_doctors = Doctor.query.all()

        appointments = Appointment.query.order_by(Appointment.date.desc(), Appointment.start_time.desc()).limit(10).all()

        transactions_sum = db.session.query(db.func.sum(Transaction.amount)).scalar() or 0.0

        return render_template(
            "admin_dashboard.html",
            admin=admin,
            patients=all_patients,
            doctors=all_doctors,
            appointments=appointments,
            transactions_sum=transactions_sum,
            user_name=session.get("user_name"),
        )
    except Exception as e:
        logger.error(f"Error loading admin dashboard: {e}")
        return handle_db_error(e)

@app.route("/admin/appointments")
@role_required(['admin'])
def admin_appointments():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = 10

        search_patient_name = request.args.get('patient', '').strip()
        search_doctor_name = request.args.get('doctor', '').strip()
        filter_date_str = request.args.get('date', '').strip()
        filter_department = request.args.get('department', '').strip()

        query = db.session.query(Appointment).join(Patient).join(Doctor)

        if search_patient_name:
            patient_name_filter = f"%{search_patient_name}%"
            query = query.filter(
                or_(
                    Patient.first_name.ilike(patient_name_filter),
                    Patient.last_name.ilike(patient_name_filter),
                    (Patient.first_name + ' ' + Patient.last_name).ilike(patient_name_filter)
                )
            )

        if search_doctor_name:
            doctor_name_filter = f"%{search_doctor_name}%"
            query = query.filter(
                or_(
                    Doctor.first_name.ilike(doctor_name_filter),
                    Doctor.last_name.ilike(doctor_name_filter),
                    (Doctor.first_name + ' ' + Doctor.last_name).ilike(doctor_name_filter)
                )
            )

        filter_date = None
        if filter_date_str:
            try:
                filter_date = datetime.strptime(filter_date_str, '%Y-%m-%d').date()
                query = query.filter(Appointment.date == filter_date)
            except ValueError:
                flash("Invalid date format entered. Please use YYYY-MM-DD.", "error")

        if filter_department:
            query = query.filter(Doctor.department.ilike(f"%{filter_department}%"))

        query = query.order_by(Appointment.date.desc(), Appointment.start_time.desc())

        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        appointments_on_page = pagination.items

        departments = db.session.query(Doctor.department).filter(Doctor.department.isnot(None), Doctor.department != '').distinct().order_by(Doctor.department).all()
        department_list = [dept[0] for dept in departments]

        return render_template(
            "admin_appointment.html",
            appointments=appointments_on_page,
            pagination=pagination,
            departments=department_list,
            user_name=session.get("user_name"),
            search_patient_name=search_patient_name,
            search_doctor_name=search_doctor_name,
            filter_date_str=filter_date_str,
            filter_department=filter_department
        )
    except Exception as e:
        logger.error(f"Error loading admin appointments: {e}")
        return handle_db_error(e)

@app.route("/admin/doctors")
@role_required(['admin'])
def admin_doctors():
    try:
        all_doctors = Doctor.query.all()
        all_specialties = Specialty.query.order_by(Specialty.name).all()
        return render_template(
            "admin_doctors.html",
            doctors=all_doctors,
            specialties=all_specialties,
            user_name=session.get("user_name"),
        )
    except Exception as e:
        logger.error(f"Error loading admin doctors: {e}")
        return handle_db_error(e)

@app.route("/admin/add_doctor", methods=["POST"])
@role_required(['admin'])
def add_doctor():
    email = request.form.get("email", "").strip()
    full_name = request.form.get("full_name", "").strip()
    password = request.form.get("password")

    if not full_name:
        flash("Full name is required.", "error")
        return redirect(url_for("admin_doctors"))

    if not validate_email_format(email):
        flash("Invalid email format.", "error")
        return redirect(url_for("admin_doctors"))

    if Doctor.query.filter_by(email=email).first():
        flash("A doctor with this email already exists.", "error")
        return redirect(url_for("admin_doctors"))

    if not password:
        flash("Password is required.", "error")
        return redirect(url_for("admin_doctors"))

    is_valid, msg = validate_password_strength(password)
    if not is_valid:
        flash(msg, "error")
        return redirect(url_for("admin_doctors"))

    try:
        dob_str = request.form.get("date_of_birth")
        date_of_birth = None
        if dob_str:
            try:
                date_of_birth = datetime.strptime(dob_str, "%Y-%m-%d").date()
            except ValueError:
                flash("Invalid date format for Date of Birth.", "error")
                return redirect(url_for("admin_doctors"))

        photo_filename = None
        if "photo" in request.files:
            file = request.files["photo"]
            if file and file.filename != "" and allowed_file(file.filename):
                filename = secure_filename(f"{email}_{file.filename}")
                file_path = os.path.join(app.config["DOCTOR_UPLOAD_FOLDER"], filename)
                file.save(file_path)
                photo_filename = filename

        name_parts = full_name.strip().split(" ", 1)
        first_name = name_parts[0]
        last_name = name_parts[1] if len(name_parts) > 1 else ""
        
        specialty_id_str = request.form.get("specialty_id")
        specialty_id = int(specialty_id_str) if specialty_id_str and specialty_id_str.isdigit() else None
        
        specialty = None
        if specialty_id:
            specialty = Specialty.query.get(specialty_id)

        new_doctor = Doctor(
            first_name=first_name,
            last_name=last_name,
            date_of_birth=date_of_birth,
            email=email,
            password=password,
            specialty_id=specialty_id,
            department=specialty.name if specialty else None,
            experience=request.form.get("experience", "").strip(),
            contact_number=request.form.get("contact_number", "").strip(),
            schedule=request.form.get("schedule", "").strip(),
            qualification=request.form.get("qualification", "").strip(),
            biography=request.form.get("biography", "").strip(),
            photo_filename=photo_filename,
        )
        db.session.add(new_doctor)
        db.session.commit()
        flash("Doctor added successfully!", "success")
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error adding doctor: {e}")
        flash(f"An unexpected error occurred: {e}", "error")

    return redirect(url_for("admin_doctors"))

@app.route("/admin/get_doctor_details/<int:doctor_id>", methods=["GET"])
@role_required(['admin'])
def get_doctor_details(doctor_id):
    try:
        doctor = Doctor.query.get_or_404(doctor_id)
        
        photo_url = (
            url_for("static", filename=f"uploads/doctors/{doctor.photo_filename}")
            if doctor.photo_filename
            else url_for("static", filename="img/default-doctor.png")
        )

        formatted_dob = doctor.date_of_birth.strftime("%Y-%m-%d") if doctor.date_of_birth else ""

        doctor_data = {
            "doctor_id": doctor.doctor_id,
            "fullName": f"{doctor.first_name} {doctor.last_name}".strip(),
            "firstName": doctor.first_name,
            "lastName": doctor.last_name,
            "date_of_birth": formatted_dob,
            "password": doctor.password,
            "specialty_id": doctor.specialty_id,
            "department": doctor.department,
            "experience": doctor.experience,
            "phone": doctor.contact_number,
            "email": doctor.email,
            "schedule": doctor.schedule,
            "qualification": doctor.qualification,
            "biography": doctor.biography,
            "photoUrl": photo_url,
        }
        return json_response(True, "Doctor details retrieved", doctor_data)
    except Exception as e:
        logger.error(f"Error getting doctor details: {e}")
        return json_response(False, "Error retrieving doctor details", status_code=500)

@app.route("/admin/update_doctor/<int:doctor_id>", methods=["POST"])
@role_required(['admin'])
def update_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    
    try:
        email = request.form.get("email", "").strip()
        full_name = request.form.get("full_name", "").strip()
        password = request.form.get("password")

        if not full_name:
            flash("Full name cannot be empty.", "error")
            return redirect(url_for("admin_doctors"))

        if email and doctor.email != email and Doctor.query.filter_by(email=email).first():
            flash("This email is already registered to another doctor.", "error")
            return redirect(url_for("admin_doctors"))

        if not password:
            flash("Password is required.", "error")
            return redirect(url_for("admin_doctors"))

        is_valid, msg = validate_password_strength(password)
        if not is_valid:
            flash(msg, "error")
            return redirect(url_for("admin_doctors"))

        name_parts = full_name.strip().split(" ", 1)
        doctor.first_name = name_parts[0]
        doctor.last_name = name_parts[1] if len(name_parts) > 1 else ""

        dob_str = request.form.get("date_of_birth")
        if dob_str:
            try:
                doctor.date_of_birth = datetime.strptime(dob_str, "%Y-%m-%d").date()
            except ValueError:
                flash("Invalid date format for Date of Birth.", "error")
                return redirect(url_for("admin_doctors"))

        doctor.email = email
        doctor.password = password
        
        specialty_id_str = request.form.get("specialty_id")
        if specialty_id_str and specialty_id_str.isdigit():
            doctor.specialty_id = int(specialty_id_str)
        else:
            doctor.specialty_id = None
        
        specialty = None
        if doctor.specialty_id:
            specialty = Specialty.query.get(doctor.specialty_id)
        doctor.department = specialty.name if specialty else None
        
        doctor.experience = request.form.get("experience", "").strip()
        doctor.contact_number = request.form.get("contact_number", "").strip()
        doctor.schedule = request.form.get("schedule", "").strip()
        doctor.qualification = request.form.get("qualification", "").strip()
        doctor.biography = request.form.get("biography", "").strip()

        if "photo" in request.files:
            file = request.files["photo"]
            if file and file.filename != "" and allowed_file(file.filename):
                filename = secure_filename(f"{doctor.doctor_id}_{file.filename}")
                file_path = os.path.join(app.config["DOCTOR_UPLOAD_FOLDER"], filename)
                file.save(file_path)
                doctor.photo_filename = filename

        db.session.commit()
        flash("Doctor updated successfully!", "success")

    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating doctor: {e}")
        flash(f"An error occurred while updating: {e}", "error")

    return redirect(url_for("admin_doctors"))

@app.route("/admin/delete_doctor/<int:doctor_id>", methods=["POST"])
@role_required(['admin'])
def delete_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    try:
        if doctor.photo_filename:
            photo_path = os.path.join(app.config["DOCTOR_UPLOAD_FOLDER"], doctor.photo_filename)
            if os.path.exists(photo_path):
                os.remove(photo_path)

        db.session.delete(doctor)
        db.session.commit()
        flash(f"Doctor {doctor.first_name} {doctor.last_name} deleted.", "success")
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting doctor: {e}")
        flash(f"Error deleting doctor: {e}", "error")
        
    return redirect(url_for("admin_doctors"))

@app.route("/admin/patients")
@role_required(['admin'])
def admin_patients():
    try:
        all_patients = Patient.query.all()
        
        current_month = datetime.now().month
        current_year = datetime.now().year
        new_patients_count = Patient.query.filter(
            db.extract('month', Patient.registration_date) == current_month,
            db.extract('year', Patient.registration_date) == current_year
        ).count()
        
        return render_template(
            "admin_patient.html",
            patients=all_patients,
            new_patients_count=new_patients_count,
            user_name=session.get("user_name"),
        )
    except Exception as e:
        logger.error(f"Error loading admin patients: {e}")
        return handle_db_error(e)

@app.route("/admin/get_patient_details/<int:patient_id>", methods=["GET"])
@role_required(['admin'])
def get_patient_details(patient_id):
    try:
        patient = Patient.query.get_or_404(patient_id)
        
        photo_url = (
            url_for("static", filename=f"uploads/patients/{patient.photo_filename}")
            if patient.photo_filename
            else url_for("static", filename="img/default-patient.png")
        )

        formatted_dob = patient.date_of_birth.strftime("%Y-%m-%d") if patient.date_of_birth else ""
        formatted_registration = patient.registration_date.strftime("%Y-%m-%d") if patient.registration_date else ""

        patient_data = {
            "patient_id": patient.patient_id,
            "first_name": patient.first_name,
            "last_name": patient.last_name,
            "date_of_birth": formatted_dob,
            "gender": patient.gender,
            "contact_number": patient.contact_number,
            "email": patient.email,
            "address": patient.address,
            "emergency_contact_name": patient.emergency_contact_name,
            "emergency_contact_number": patient.emergency_contact_number,
            "registration_date": formatted_registration,
            "photoUrl": photo_url,
        }
        return json_response(True, "Patient details retrieved", patient_data)
    except Exception as e:
        logger.error(f"Error getting patient details: {e}")
        return json_response(False, "Error retrieving patient details", status_code=500)

@app.route("/admin/update_patient/<int:patient_id>", methods=["POST"])
@role_required(['admin'])
def update_patient(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    
    try:
        patient.first_name = request.form.get("first_name", "").strip()
        patient.last_name = request.form.get("last_name", "").strip()
        patient.contact_number = request.form.get("contact_number", "").strip()
        
        email = request.form.get("email", "").strip()
        if email and validate_email_format(email):
            patient.email = email
        else:
            flash("Invalid email format.", "error")
            return redirect(url_for("admin_patients"))
            
        patient.gender = request.form.get("gender")
        patient.address = request.form.get("address", "").strip()
        patient.emergency_contact_name = request.form.get("emergency_contact_name", "").strip()
        patient.emergency_contact_number = request.form.get("emergency_contact_number", "").strip()

        dob_str = request.form.get("date_of_birth")
        if dob_str:
            try:
                patient.date_of_birth = datetime.strptime(dob_str, "%Y-%m-%d").date()
            except ValueError:
                flash("Invalid date format for Date of Birth.", "error")
                return redirect(url_for("admin_patients"))

        if "photo" in request.files:
            file = request.files["photo"]
            if file and file.filename != "" and allowed_file(file.filename):
                filename = secure_filename(f"{patient.patient_id}_{file.filename}")
                file_path = os.path.join(app.config["PATIENT_UPLOAD_FOLDER"], filename)
                file.save(file_path)
                patient.photo_filename = filename

        db.session.commit()
        flash("Patient updated successfully!", "success")

    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating patient: {e}")
        flash(f"An error occurred while updating: {e}", "error")

    return redirect(url_for("admin_patients"))

@app.route("/admin/delete_patient/<int:patient_id>", methods=["POST"])
@role_required(['admin'])
def delete_patient(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    try:
        if patient.photo_filename:
            photo_path = os.path.join(app.config["PATIENT_UPLOAD_FOLDER"], patient.photo_filename)
            if os.path.exists(photo_path):
                os.remove(photo_path)

        db.session.delete(patient)
        db.session.commit()
        flash(f"Patient {patient.first_name} {patient.last_name} deleted successfully.", "success")
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting patient: {e}")
        flash(f"Error deleting patient: {e}", "error")
        
    return redirect(url_for("admin_patients"))

@app.route("/admin/settings")
@role_required(['admin'])
def admin_settings():
    try:
        admin_id = session.get('user_id')
        admin = Administrator.query.get(admin_id)

        if not admin:
            flash("Admin account not found.", "error")
            session.clear()
            return redirect(url_for('login'))

        admin_profile = {
            'first_name': admin.first_name or '',
            'last_name': admin.last_name or '',
            'name': admin.full_name or "Administrator",
            'email': admin.email,
            'photo_url': url_for('static', filename=f'uploads/admins/{admin.photo_filename}') if admin.photo_filename else url_for('static', filename='img/default-avatar.png'),
            'last_updated': admin.updated_at.strftime('%Y-%m-%d %H:%M') if admin.updated_at else 'Never'
        }

        all_specialties = Specialty.query.order_by(Specialty.name).all()
        hero_images = get_hero_images()
        current_hero_urls = get_current_hero_images()

        return render_template(
            "admin_settings.html",
            specialties=all_specialties,
            admin_profile=admin_profile,
            current_hero_urls=current_hero_urls,  # Changed to plural
            hero_images=hero_images,
            user_name=session.get("user_name"),
        )
    except Exception as e:
        logger.error(f"Error loading admin settings: {e}")
        return handle_db_error(e)

# ==============================================================================
# HERO IMAGE MANAGEMENT ROUTES (UPDATED FOR MULTIPLE ACTIVE IMAGES)
# ==============================================================================

@app.route("/admin/upload_hero_image", methods=["POST"])
@role_required(['admin'])
def upload_hero_image():
    if 'hero_image_file' not in request.files:
        flash('No file part selected.', 'error')
        return redirect(url_for('admin_settings'))

    file = request.files['hero_image_file']

    if file.filename == '':
        flash('No image selected for upload.', 'error')
        return redirect(url_for('admin_settings'))

    if file and allowed_file(file.filename):
        file.seek(0, 2)
        file_size = file.tell()
        file.seek(0)
        
        if file_size > 5 * 1024 * 1024:
            flash('File size must be less than 5MB.', 'error')
            return redirect(url_for('admin_settings'))

        filename = secure_filename(file.filename)
        base_name, extension = os.path.splitext(filename)
        unique_filename = f"{base_name}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}{extension}"
        
        save_path = os.path.join(app.config['HERO_UPLOAD_FOLDER'], unique_filename)

        try:
            os.makedirs(app.config['HERO_UPLOAD_FOLDER'], exist_ok=True)
            file.save(save_path)
            
            alt_text = request.form.get('alt_text', '').strip()
            display_order = request.form.get('display_order', 0, type=int)
            
            new_hero_image = HeroImage(
                filename=unique_filename,
                alt_text=alt_text if alt_text else None,
                display_order=display_order,
                is_active=True  # New images are active by default
            )
            
            db.session.add(new_hero_image)
            db.session.commit()
            
            flash('Hero image uploaded successfully!', 'success')
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error uploading hero image: {e}")
            flash(f'Error saving hero image: {str(e)}', 'error')

    else:
        flash('Invalid file type. Allowed types are png, jpg, jpeg, gif.', 'error')

    return redirect(url_for('admin_settings'))

@app.route("/admin/toggle_hero_image/<int:image_id>", methods=["POST"])
@role_required(['admin'])
def toggle_hero_image(image_id):
    try:
        hero_image = HeroImage.query.get_or_404(image_id)
        hero_image.is_active = not hero_image.is_active
        
        db.session.commit()
        
        status = "activated" if hero_image.is_active else "deactivated"
        flash(f'Hero image {status} successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error toggling hero image: {e}")
        flash(f'Error toggling hero image: {str(e)}', 'error')

    return redirect(url_for('admin_settings'))

@app.route("/admin/delete_hero_image/<int:image_id>", methods=["POST"])
@role_required(['admin'])
def delete_hero_image(image_id):
    try:
        image_record = HeroImage.query.get_or_404(image_id)

        file_path = os.path.join(app.config['HERO_UPLOAD_FOLDER'], image_record.filename)

        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Deleted hero image file: {file_path}")

        db.session.delete(image_record)
        db.session.commit()
        flash(f"Hero image deleted successfully.", "success")

    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting hero image: {e}")
        flash(f"Error deleting hero image: {str(e)}", "error")

    return redirect(url_for('admin_settings'))

@app.route("/admin/update_hero_image/<int:image_id>", methods=["POST"])
@role_required(['admin'])
def update_hero_image(image_id):
    hero_image = HeroImage.query.get_or_404(image_id)
    
    try:
        data = request.get_json()
        if not data:
            return json_response(False, "No data provided", status_code=400)
        
        if 'alt_text' in data:
            hero_image.alt_text = data['alt_text'].strip() or None
        
        if 'display_order' in data:
            hero_image.display_order = data['display_order']
        
        db.session.commit()
        
        return json_response(True, "Hero image updated successfully!", {
            "image": {
                "id": hero_image.id,
                "filename": hero_image.filename,
                "alt_text": hero_image.alt_text,
                "display_order": hero_image.display_order,
                "url": hero_image.url
            }
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating hero image: {e}")
        return json_response(False, f"Error updating hero image: {str(e)}", status_code=500)

@app.route('/admin/update_profile', methods=['POST'])
@role_required(['admin'])
def update_admin_profile():
    admin_id = session.get('user_id')
    admin = Administrator.query.get_or_404(admin_id)
    
    try:
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        profile_photo = request.files.get('profile_photo')
        
        if not first_name or not last_name:
            flash('First name and last name are required.', 'error')
            return redirect(url_for('admin_settings'))
        
        admin.first_name = first_name
        admin.last_name = last_name
        admin.full_name = f"{first_name} {last_name}"
        
        if profile_photo and profile_photo.filename and allowed_file(profile_photo.filename):
            filename = secure_filename(f"admin_{admin_id}_{profile_photo.filename}")
            file_path = os.path.join(app.config['ADMIN_UPLOAD_FOLDER'], filename)
            profile_photo.save(file_path)
            admin.photo_filename = filename
        
        session['user_name'] = admin.full_name
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating admin profile: {e}")
        flash(f'Error updating profile: {str(e)}', 'error')
    
    return redirect(url_for('admin_settings'))

@app.route("/admin/add_specialty", methods=["POST"])
@role_required(['admin'])
def add_specialty():
    specialty_name = request.form.get("specialty-name", "").strip()
    if not specialty_name:
        flash("Specialty name cannot be empty.", "error")
        return redirect(url_for("admin_settings"))

    existing_specialty = Specialty.query.filter(db.func.lower(Specialty.name) == db.func.lower(specialty_name)).first()
    if existing_specialty:
        flash("This specialty already exists.", "error")
        return redirect(url_for("admin_settings"))

    try:
        new_specialty = Specialty(name=specialty_name)
        db.session.add(new_specialty)
        db.session.commit()
        flash(f'Specialty "{specialty_name}" added successfully!', "success")
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error adding specialty: {e}")
        flash(f"An error occurred: {e}", "error")

    return redirect(url_for("admin_settings"))

@app.route('/admin/delete_specialty/<int:specialty_id>', methods=['POST'])
@role_required(['admin'])
def delete_specialty(specialty_id):
    specialty_to_delete = Specialty.query.get_or_404(specialty_id)
    doctors_with_specialty = Doctor.query.filter_by(specialty_id=specialty_id).first()
    if doctors_with_specialty:
        flash(f'Cannot delete "{specialty_to_delete.name}" as it is assigned to one or more doctors.', 'error')
        return redirect(url_for('admin_settings'))

    try:
        db.session.delete(specialty_to_delete)
        db.session.commit()
        flash(f'Specialty "{specialty_to_delete.name}" has been deleted.', 'success')
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting specialty: {e}")
        flash(f"An error occurred: {e}", 'error')

    return redirect(url_for('admin_settings'))

@app.route("/admin/settings/specialty/update/<int:specialty_id>", methods=["POST"])
@role_required(['admin'])
def update_specialty(specialty_id):
    specialty = Specialty.query.get_or_404(specialty_id)
    data = request.get_json()
    if not data:
        return json_response(False, "No data provided", status_code=400)
        
    new_name = data.get('name', '').strip()
    
    if not new_name:
        return json_response(False, "Specialty name cannot be empty")
    
    existing = Specialty.query.filter(
        Specialty.name.ilike(new_name),
        Specialty.id != specialty_id
    ).first()
    
    if existing:
        return json_response(False, "This specialty already exists")
    
    try:
        specialty.name = new_name
        db.session.commit()
        return json_response(True, "Specialty updated successfully")
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating specialty: {e}")
        return json_response(False, f"Error updating specialty: {str(e)}")

@app.route('/admin/profile', methods=['GET', 'POST'])
@role_required(['admin'])
def admin_profile():
    admin_id = session.get('user_id')
    admin = Administrator.query.get_or_404(admin_id)

    if request.method == 'POST':
        admin.full_name = request.form.get('full-name', '').strip()
        
        email = request.form.get('email', '').strip()
        if validate_email_format(email):
            admin.email = email
        else:
            flash('Invalid email format.', 'error')
            return redirect(url_for('admin_profile'))
            
        admin.username = request.form.get('username', '').strip()
        
        if 'admin-photo' in request.files:
            file = request.files['admin-photo']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(f"{admin.admin_id}_{file.filename}")
                file_path = os.path.join(app.config['ADMIN_UPLOAD_FOLDER'], filename)
                file.save(file_path)
                admin.photo_filename = filename
        
        try:
            db.session.commit()
            session['user_name'] = admin.full_name
            flash('Profile updated successfully!', 'success')
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error updating admin profile: {e}")
            flash(f'Error updating profile: {e}', 'error')
        
        return redirect(url_for('admin_profile'))

    return render_template('admin_profile.html', admin=admin, user_name=session.get('user_name'))

# ==============================================================================
# ERROR HANDLERS
# ==============================================================================

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    logger.error(f"500 error: {error}")
    return render_template('500.html'), 500

@app.errorhandler(413)
def too_large(error):
    flash('File size too large. Maximum allowed size is 5MB.', 'error')
    return redirect(request.referrer or url_for('index'))

# ==============================================================================
# MAIN EXECUTION BLOCK
# ==============================================================================

if __name__ == "__main__":
    with app.app_context():
        # Create upload directories
        for folder in [DOCTOR_UPLOAD_FOLDER, PATIENT_UPLOAD_FOLDER, ADMIN_UPLOAD_FOLDER, HERO_UPLOAD_FOLDER]:
            if not os.path.exists(folder):
                os.makedirs(folder)
                logger.info(f"Created directory: {folder}")

        # Create database tables
        try:
            db.create_all()
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Error creating database tables: {e}")

        logger.info("HMS Application started successfully!")
        print("HMS Application started successfully!")
        print("Available routes:")
        print("  - / (Homepage)")
        print("  - /login (Patient, Doctor, Admin login)")
        print("  - /forgot_password (Password reset)")
        print("  - /register_patient (Patient registration)")
        print("  - /dashboard (Patient dashboard)")
        print("  - /doctor_dashboard (Doctor dashboard)")
        print("  - /admin_dashboard (Admin dashboard)")
        print("  - /admin/appointments (Admin appointments management)")
        print("  - /admin/doctors (Admin doctors management)")
        print("  - /admin/patients (Admin patients management)")
        print("  - /admin/settings (Admin settings)")
        print("  - /admin/upload_hero_image (Upload hero image)")
        print("  - /admin/toggle_hero_image/<image_id> (Toggle hero image activation)")
        print("  - /admin/delete_hero_image/<image_id> (Delete hero image)")

    app.run(debug=True, host='0.0.0.0', port=5000)