import os
from datetime import datetime, date as dt_date

from flask import (Flask, flash, jsonify, redirect, render_template, request,
                   session, url_for)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename

# ==============================================================================
# APP CONFIGURATION
# ==============================================================================

app = Flask(__name__)
app.config["SECRET_KEY"] = "a-very-secret-key-for-hms-change-this"
app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:@localhost/hms"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Define upload folders and allowed extensions
DOCTOR_UPLOAD_FOLDER = "static/uploads/doctors"
PATIENT_UPLOAD_FOLDER = "static/uploads/patients"
ADMIN_UPLOAD_FOLDER = "static/uploads/admins" # New folder for admin photos
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
app.config["DOCTOR_UPLOAD_FOLDER"] = DOCTOR_UPLOAD_FOLDER
app.config["PATIENT_UPLOAD_FOLDER"] = PATIENT_UPLOAD_FOLDER
app.config["ADMIN_UPLOAD_FOLDER"] = ADMIN_UPLOAD_FOLDER # Add to config

db = SQLAlchemy(app)


# ==============================================================================
# HELPER FUNCTIONS
# ==============================================================================

def allowed_file(filename):
    """Checks if the uploaded file has an allowed extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ==============================================================================
# DATABASE MODELS
# ==============================================================================

class Patient(db.Model):
    __tablename__ = "Patients"
    # ... (existing code)
    patient_id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(10))
    contact_number = db.Column(db.String(15), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    address = db.Column(db.Text)
    emergency_contact_name = db.Column(db.String(100))
    emergency_contact_number = db.Column(db.String(15))
    registration_date = db.Column(
        db.DateTime, nullable=False, default=datetime.utcnow
    )
    photo_filename = db.Column(db.String(255), nullable=True)

    appointments = db.relationship(
        "Appointment", back_populates="patient", cascade="all, delete-orphan"
    )

class Specialty(db.Model):
    __tablename__ = "Specialties"
    # ... (existing code)
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)

    doctors = db.relationship("Doctor", back_populates="specialty")


class Doctor(db.Model):
    __tablename__ = "Doctors"
    # ... (existing code)
    doctor_id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    contact_number = db.Column(db.String(20))

    specialty_id = db.Column(db.Integer, db.ForeignKey("Specialties.id"))
    specialty = db.relationship("Specialty", back_populates="doctors")

    department = db.Column(
        db.String(100)
    )
    experience = db.Column(db.String(50))
    qualification = db.Column(db.String(255))
    schedule = db.Column(db.String(255))
    biography = db.Column(db.Text)
    photo_filename = db.Column(db.String(255), nullable=True)

    appointments = db.relationship(
        "Appointment", back_populates="doctor", cascade="all, delete-orphan"
    )

class Administrator(db.Model):
    __tablename__ = "Administrator"
    admin_id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    full_name = db.Column(db.String(100))
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default="admin")
    photo_filename = db.Column(db.String(255), nullable=True) # Add photo field

class Appointment(db.Model):
    __tablename__ = "Appointments"
    # ... (existing code)
    appointment_id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("Patients.patient_id"))
    doctor_id = db.Column(db.Integer, db.ForeignKey("Doctors.doctor_id"))
    date = db.Column(db.Date)
    start_time = db.Column(db.Time)
    end_time = db.Column(db.Time)
    status = db.Column(db.String(20))

    patient = db.relationship("Patient", back_populates="appointments")
    doctor = db.relationship("Doctor", back_populates="appointments")


class Transaction(db.Model):
    __tablename__ = "Transactions"
    # ... (existing code)
    transaction_id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(
        db.Integer, db.ForeignKey("Appointments.appointment_id")
    )
    amount = db.Column(db.Float)
    date = db.Column(db.Date, default=datetime.utcnow)
    status = db.Column(db.String(50))


# ... (existing routes from login to logout)

# ==============================================================================
# DASHBOARD ROUTES
# ==============================================================================
@app.route("/")
def index():
    all_doctors = Doctor.query.all()
    return render_template("homepage.html", doctors=all_doctors)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        patient = Patient.query.filter_by(email=email).first()
        if patient and patient.password == password:
            session["user_id"] = patient.patient_id
            session["user_name"] = f"{patient.first_name} {patient.last_name}"
            session["role"] = "patient"
            flash("Patient logged in successfully!", "success")
            return redirect(url_for("dashboard"))

        doctor = Doctor.query.filter_by(email=email).first()
        if doctor and doctor.password == password:
            session["user_id"] = doctor.doctor_id
            session["user_name"] = f"{doctor.first_name} {doctor.last_name}"
            session["role"] = "doctor"
            flash("Doctor logged in successfully!", "success")
            return redirect(url_for("doctor_dashboard"))

        admin = Administrator.query.filter_by(email=email).first()
        if admin and admin.password == password:
            session["user_id"] = admin.admin_id
            session["user_name"] = admin.full_name
            session["role"] = "admin"
            flash("Admin logged in successfully!", "success")
            return redirect(url_for("admin_dashboard"))

        flash("Invalid email or password.", "error")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/register_patient", methods=["GET", "POST"])
def register_patient():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirmpassword")

        if password != confirm_password:
            return render_template("registerpatient.html", error="Passwords do not match.")

        if Patient.query.filter_by(email=email).first():
            return render_template("registerpatient.html", error="Email already registered.")

        dob_str = request.form.get("dob")
        if not dob_str:
            return render_template("registerpatient.html", error="Date of birth is required.")

        try:
            dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
        except ValueError:
            return render_template(
                "registerpatient.html",
                error="Invalid date format for Date of Birth. Please use YYYY-MM-DD.",
            )

        photo_filename = None
        if "profile-pic" in request.files:
            file = request.files["profile-pic"]
            if file and file.filename != "" and allowed_file(file.filename):
                filename = secure_filename(f"{email}_{file.filename}")
                file.save(os.path.join(app.config["PATIENT_UPLOAD_FOLDER"], filename))
                photo_filename = filename

        try:
            new_patient = Patient(
                first_name=request.form.get("first-name"),
                last_name=request.form.get("last-name"),
                date_of_birth=dob,
                gender=request.form.get("gender"),
                contact_number=request.form.get("mobile"),
                email=email,
                password=password,
                address=request.form.get("address"),
                emergency_contact_name=request.form.get("emergency_contact_name"),
                emergency_contact_number=request.form.get("emergency_contact_number"),
                photo_filename=photo_filename,
            )
            db.session.add(new_patient)
            db.session.commit()

            flash("Registration successful! You can now log in.", "success")
            return redirect(url_for("login"))
        except Exception as e:
            db.session.rollback()
            return render_template(
                "registerpatient.html",
                error=f"An error occurred during registration: {e}",
            )

    return render_template("registerpatient.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))

@app.route("/dashboard")
def dashboard():
    if "role" in session and session["role"] == "patient":
        patient_id = session.get("user_id")
        patient = Patient.query.get(patient_id)
        if not patient:
            flash("Patient not found. Please log in again.", "error")
            return redirect(url_for("logout"))

        all_doctors = Doctor.query.all()
        my_appointments = (
            Appointment.query.filter_by(patient_id=patient_id)
            .order_by(Appointment.date.desc())
            .all()
        )

        today = dt_date.today()
        my_appointments_today = [
            appt for appt in my_appointments if appt.date == today
        ]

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

    flash("Access denied. Patients only.", "error")
    return redirect(url_for("login"))


@app.route("/doctor_dashboard")
def doctor_dashboard():
    if "role" in session and session["role"] == "doctor":
        doctor_id = session.get("user_id")
        doctor = Doctor.query.get(doctor_id)
        if not doctor:
            flash("Doctor not found.", "error")
            return redirect(url_for("logout"))
        return render_template(
            "doctor_dashboard.html", user_name=session.get("user_name"), doctor=doctor
        )

    flash("Access denied. Doctors only.", "error")
    return redirect(url_for("login"))


@app.route("/admin_dashboard")
def admin_dashboard():
    if "role" not in session or session["role"] != "admin":
        flash("Access denied. Admins only.", "error")
        return redirect(url_for("login"))
    
    admin_id = session.get('user_id')
    admin = Administrator.query.get(admin_id)

    all_patients = Patient.query.all()
    all_doctors = Doctor.query.all()

    appointments = Appointment.query.order_by(
        Appointment.date.desc(), Appointment.start_time.desc()
    ).limit(10).all()

    transactions_sum = (
        db.session.query(db.func.sum(Transaction.amount)).scalar() or 0.0
    )

    return render_template(
        "admin_dashboard.html",
        admin=admin,
        patients=all_patients,
        doctors=all_doctors,
        appointments=appointments,
        transactions_sum=transactions_sum,
        user_name=session.get("user_name"),
    )


# ... (existing admin doctor management routes)

# ==============================================================================
# ADMIN SETTINGS & PROFILE
# ==============================================================================
@app.route("/admin/doctors")
def admin_doctors():
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))
    all_doctors = Doctor.query.all()
    all_specialties = Specialty.query.all()
    return render_template(
        "admin_doctors.html",
        doctors=all_doctors,
        specialties=all_specialties,
        user_name=session.get("user_name"),
    )


@app.route("/admin/add_doctor", methods=["POST"])
def add_doctor():
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    all_doctors = Doctor.query.all()
    all_specialties = Specialty.query.all()
    user_name = session.get("user_name")
    email = request.form.get("email")
    full_name = request.form.get("full-name")

    if not email:
        return render_template(
            "admin_doctors.html",
            doctors=all_doctors,
            specialties=all_specialties,
            user_name=user_name,
            add_doctor_error="Email is required.",
        )
    if Doctor.query.filter_by(email=email).first():
        return render_template(
            "admin_doctors.html",
            doctors=all_doctors,
            specialties=all_specialties,
            user_name=user_name,
            add_doctor_error="A doctor with this email already exists.",
        )
    if not full_name:
        return render_template(
            "admin_doctors.html",
            doctors=all_doctors,
            specialties=all_specialties,
            user_name=user_name,
            add_doctor_error="Full name is required.",
        )

    try:
        photo_filename = None
        if "doctor-photo" in request.files:
            file = request.files["doctor-photo"]
            if file and file.filename != "" and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                file.save(os.path.join(app.config["DOCTOR_UPLOAD_FOLDER"], filename))
                photo_filename = filename

        name_parts = full_name.strip().split(" ", 1)
        first_name = name_parts[0]
        last_name = name_parts[1] if len(name_parts) > 1 else ""

        new_doctor = Doctor(
            first_name=first_name,
            last_name=last_name,
            email=email,
            password="defaultpassword",
            specialty_id=request.form.get("specialty"),  # Now specialty_id
            department=request.form.get("department"),
            experience=request.form.get("experience"),
            contact_number=request.form.get("phone"),
            schedule=request.form.get("schedule"),
            qualification=request.form.get("qualification"),
            biography=request.form.get("biography"),
            photo_filename=photo_filename,
        )
        db.session.add(new_doctor)
        db.session.commit()
        flash("Doctor added successfully!", "success")
    except Exception as e:
        db.session.rollback()
        return render_template(
            "admin_doctors.html",
            doctors=all_doctors,
            specialties=all_specialties,
            user_name=user_name,
            add_doctor_error=f"An unexpected error occurred: {e}",
        )

    return redirect(url_for("admin_doctors"))


@app.route("/admin/doctor/<int:doctor_id>")
def get_doctor(doctor_id):
    if "role" not in session or session["role"] != "admin":
        return jsonify({"error": "Unauthorized"}), 403

    doctor = Doctor.query.get_or_404(doctor_id)
    photo_url = (
        url_for("static", filename=f"uploads/doctors/{doctor.photo_filename}")
        if doctor.photo_filename
        else url_for("static", filename="img/default-doctor.png")
    )

    doctor_data = {
        "id": doctor.doctor_id,
        "firstName": doctor.first_name,
        "lastName": doctor.last_name,
        "specialty": doctor.specialty.name if doctor.specialty else "",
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
    return jsonify(doctor_data)


@app.route("/admin/edit_doctor/<int:doctor_id>", methods=["POST"])
def edit_doctor(doctor_id):
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    doctor = Doctor.query.get_or_404(doctor_id)
    email = request.form.get("email")

    existing_doctor = Doctor.query.filter(
        Doctor.email == email, Doctor.doctor_id != doctor_id
    ).first()
    if existing_doctor:
        flash("This email is already registered to another doctor.", "error")
        return redirect(url_for("admin_doctors"))

    full_name = request.form.get("full-name")
    if full_name:
        name_parts = full_name.strip().split(" ", 1)
        doctor.first_name = name_parts[0]
        doctor.last_name = name_parts[1] if len(name_parts) > 1 else ""

    doctor.email = email
    doctor.specialty_id = request.form.get("specialty")
    doctor.department = request.form.get("department")
    doctor.experience = request.form.get("experience")
    doctor.contact_number = request.form.get("phone")
    doctor.schedule = request.form.get("schedule")
    doctor.qualification = request.form.get("qualification")
    doctor.biography = request.form.get("biography")

    if "doctor-photo" in request.files:
        file = request.files["doctor-photo"]
        if file and file.filename != "" and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config["DOCTOR_UPLOAD_FOLDER"], filename))
            doctor.photo_filename = filename

    db.session.commit()
    flash("Doctor updated successfully!", "success")
    return redirect(url_for("admin_doctors"))


@app.route("/admin/delete_doctor/<int:doctor_id>", methods=["POST"])
def delete_doctor(doctor_id):
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    doctor = Doctor.query.get_or_404(doctor_id)
    if doctor.photo_filename:
        photo_path = os.path.join(
            app.config["DOCTOR_UPLOAD_FOLDER"], doctor.photo_filename
        )
        if os.path.exists(photo_path):
            os.remove(photo_path)

    db.session.delete(doctor)
    db.session.commit()
    flash(f"Doctor {doctor.first_name} {doctor.last_name} deleted.", "success")
    return redirect(url_for("admin_doctors"))
@app.route("/admin/settings")
def admin_settings():
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    all_specialties = Specialty.query.order_by(Specialty.name).all()

    return render_template(
        "admin_settings.html",
        specialties=all_specialties,
        user_name=session.get("user_name"),
    )


@app.route("/admin/add_specialty", methods=["POST"])
def add_specialty():
    if "role" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    specialty_name = request.form.get("specialty-name")
    if not specialty_name:
        flash("Specialty name cannot be empty.", "error")
        return redirect(url_for("admin_settings"))

    existing_specialty = Specialty.query.filter_by(name=specialty_name).first()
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
        flash(f"An error occurred: {e}", "error")

    return redirect(url_for("admin_settings"))

@app.route('/admin/delete_specialty/<int:specialty_id>', methods=['POST'])
def delete_specialty(specialty_id):
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))

    specialty_to_delete = Specialty.query.get_or_404(specialty_id)

    # Check if the specialty is in use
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
        flash(f"An error occurred: {e}", 'error')

    return redirect(url_for('admin_settings'))


@app.route('/admin/profile', methods=['GET', 'POST'])
def admin_profile():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    
    admin_id = session.get('user_id')
    admin = Administrator.query.get_or_404(admin_id)

    if request.method == 'POST':
        # Update details
        admin.full_name = request.form.get('full-name')
        admin.email = request.form.get('email')
        admin.username = request.form.get('username')
        
        # Handle file upload
        if 'admin-photo' in request.files:
            file = request.files['admin-photo']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(f"{admin.admin_id}_{file.filename}")
                file.save(os.path.join(app.config['ADMIN_UPLOAD_FOLDER'], filename))
                admin.photo_filename = filename
        
        try:
            db.session.commit()
            # Update session name in case it changed
            session['user_name'] = admin.full_name
            flash('Profile updated successfully!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating profile: {e}', 'error')
        
        return redirect(url_for('admin_profile'))

    return render_template('admin_profile.html', admin=admin, user_name=session.get('user_name'))


# ... (existing book_appointment route and main execution block)
@app.route("/book_appointment", methods=["POST"])
def book_appointment():
    if "role" not in session or session["role"] != "patient":
        flash("You must be logged in as a patient to book appointments.", "error")
        return redirect(url_for("login"))

    try:
        patient_id = session["user_id"]
        doctor_id = request.form.get("doctor_id")
        date_str = request.form.get("date")
        time_str = request.form.get("start_time")

        appointment_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        start_time = datetime.strptime(time_str, "%H:%M").time()

        new_appointment = Appointment(
            patient_id=patient_id,
            doctor_id=doctor_id,
            date=appointment_date,
            start_time=start_time,
            status="Scheduled",
        )
        db.session.add(new_appointment)
        db.session.commit()
        flash("Your appointment has been booked successfully!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"An error occurred while booking your appointment: {e}", "error")

    return redirect(url_for("dashboard"))

if __name__ == "__main__":
    with app.app_context():
        # Create upload folders if they don't exist
        if not os.path.exists(DOCTOR_UPLOAD_FOLDER):
            os.makedirs(DOCTOR_UPLOAD_FOLDER)
        if not os.path.exists(PATIENT_UPLOAD_FOLDER):
            os.makedirs(PATIENT_UPLOAD_FOLDER)
        if not os.path.exists(ADMIN_UPLOAD_FOLDER): # Create admin folder
            os.makedirs(ADMIN_UPLOAD_FOLDER)

        # Create database tables
        db.create_all()

    app.run(debug=True)

