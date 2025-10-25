import os
from datetime import datetime
from flask import Blueprint, render_template, request, flash, redirect, url_for, current_app, session
from app.utils import handle_db_error
from werkzeug.utils import secure_filename
from app import db
from app.models import Patient, Doctor, Appointment
from app.utils import allowed_file, role_required, validate_email_format, validate_password_strength

bp = Blueprint('patient', __name__)

@bp.route("/register_patient", methods=["GET", "POST"])
def register():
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
            if dob >= datetime.today().date():
                return render_template("registerpatient.html", error="Date of birth must be in the past.")
        except ValueError:
            return render_template("registerpatient.html", error="Invalid date format for Date of Birth.")

        photo_filename = None
        if "profile-pic" in request.files:
            file = request.files["profile-pic"]
            if file and file.filename != "" and allowed_file(file.filename):
                filename = secure_filename(f"{email}_{file.filename}")
                file.save(os.path.join(current_app.config["PATIENT_UPLOAD_FOLDER"], filename))
                photo_filename = filename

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
            return redirect(url_for("auth.login"))
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error registering patient: {e}")
            return render_template("registerpatient.html", error=f"An error occurred during registration: {e}")

    return render_template("registerpatient.html")

@bp.route("/dashboard")
@role_required(['patient'])
def dashboard():
    try:
        patient_id = session.get("user_id")
        patient = Patient.query.get(patient_id)
        if not patient:
            flash("Patient not found. Please log in again.", "error")
            return redirect(url_for("auth.logout"))

        all_doctors = Doctor.query.all()
        my_appointments = Appointment.query.filter_by(patient_id=patient_id).order_by(Appointment.date.desc()).all()

        today = datetime.today().date()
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
        current_app.logger.error(f"Error loading patient dashboard: {e}")
        return handle_db_error(e)

@bp.route("/book_appointment", methods=["POST"])
@role_required(['patient'])
def book_appointment():
    try:
        patient_id = session["user_id"]
        doctor_id = request.form.get("doctor_id")
        date_str = request.form.get("date")
        time_str = request.form.get("start_time")

        if not all([doctor_id, date_str, time_str]):
            flash("Please fill all required fields.", "error")
            return redirect(url_for("patient.dashboard"))

        appointment_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        if appointment_date < datetime.today().date():
            flash("Cannot book appointments in the past.", "error")
            return redirect(url_for("patient.dashboard"))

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
        current_app.logger.error(f"Error booking appointment: {e}")
        flash(f"An error occurred while booking your appointment: {e}", "error")

    return redirect(url_for("patient.dashboard"))