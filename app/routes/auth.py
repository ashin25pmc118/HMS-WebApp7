from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, flash, redirect, url_for, session, current_app
from app import db
from app.models import Patient, Doctor, Administrator, PasswordReset
from app.utils import (validate_email_format, validate_password_strength, 
                      generate_reset_token, send_reset_email, json_response)

bp = Blueprint('auth', __name__)

@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.", "error")
            return redirect(url_for("auth.login"))

        # Check patient
        patient = Patient.query.filter_by(email=email).first()
        if patient and patient.password == password:
            session["user_id"] = patient.patient_id
            session["user_name"] = f"{patient.first_name} {patient.last_name}"
            session["role"] = "patient"
            flash("Patient logged in successfully!", "success")
            return redirect(url_for("patient.dashboard"))

        # Check doctor
        doctor = Doctor.query.filter_by(email=email).first()
        if doctor and doctor.password == password:
            session["user_id"] = doctor.doctor_id
            session["user_name"] = f"{doctor.first_name} {doctor.last_name}"
            session["role"] = "doctor"
            flash("Doctor logged in successfully!", "success")
            return redirect(url_for("doctor.dashboard"))

        # Check admin
        admin = Administrator.query.filter_by(email=email).first()
        if admin and admin.password == password:
            session["user_id"] = admin.admin_id
            session["user_name"] = admin.full_name or f"{admin.first_name} {admin.last_name}" if admin.first_name else "Administrator"
            session["role"] = "admin"
            flash("Admin logged in successfully!", "success")
            return redirect(url_for("admin.dashboard"))

        flash("Invalid email or password.", "error")
        return redirect(url_for("auth.login"))

    return render_template("login.html")

@bp.route("/forgot_password", methods=["GET", "POST"])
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
            current_app.logger.error(f"Error in forgot_password: {e}")
            return json_response(False, "An error occurred. Please try again.", status_code=500)
    
    return render_template("reset_password.html")

@bp.route("/reset_password/<token>", methods=["GET", "POST"])
def reset_password(token):
    reset_record = PasswordReset.query.filter_by(token=token, used=False).first()
    
    if not reset_record:
        flash("Invalid or expired reset token.", "error")
        return redirect(url_for('auth.login'))
    
    if reset_record.expires_at < datetime.utcnow():
        flash("Reset token has expired.", "error")
        return redirect(url_for('auth.login'))
    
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
                return redirect(url_for('auth.login'))
            else:
                flash("User not found.", "error")
                
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error resetting password: {e}")
            flash("An error occurred while resetting password.", "error")
    
    return render_template("reset_password.html", token=token)

@bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for('auth.login'))