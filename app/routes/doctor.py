from flask import Blueprint, render_template, flash, redirect, url_for, request, current_app, session
from app import db
from app.models import Doctor, Appointment, Patient
from app.utils import role_required, json_response, handle_db_error
from sqlalchemy import or_
from datetime import datetime

bp = Blueprint('doctor', __name__)

@bp.route("/doctor_dashboard")
@role_required(['doctor'])
def dashboard():
    try:
        doctor_id = session.get("user_id")
        doctor = Doctor.query.get(doctor_id)
        if not doctor:
            flash("Doctor not found.", "error")
            return redirect(url_for("auth.logout"))
        
        upcoming_appointments = (
            Appointment.query.filter_by(doctor_id=doctor_id)
            .filter(Appointment.status.in_(['scheduled', 'inprogress']))
            .order_by(Appointment.date.asc(), Appointment.start_time.asc())
            .all()
        )
        
        today = datetime.today().date()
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
        current_app.logger.error(f"Error loading doctor dashboard: {e}")
        return handle_db_error(e)

@bp.route('/doctor/appointment/<int:appointment_id>/details')
@role_required(['doctor'])
def get_appointment_details(appointment_id):
    try:
        appointment = Appointment.query.get_or_404(appointment_id)
        
        if appointment.doctor_id != session['user_id']:
            return json_response(False, "Access denied", status_code=403)
        
        patient_age = None
        if appointment.patient.date_of_birth:
            today = datetime.today().date()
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
        current_app.logger.error(f"Error getting appointment details: {e}")
        return json_response(False, "Error retrieving appointment details", status_code=500)

@bp.route('/doctor/appointment/<int:appointment_id>/complete', methods=['POST'])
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
        current_app.logger.error(f"Error completing appointment: {e}")
        return json_response(False, str(e), status_code=500)

@bp.route('/doctor/appointment/<int:appointment_id>/notes', methods=['POST'])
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
        current_app.logger.error(f"Error saving appointment notes: {e}")
        return json_response(False, str(e), status_code=500)

@bp.route('/doctor/appointment/<int:appointment_id>/cancel', methods=['POST'])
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
        current_app.logger.error(f"Error cancelling appointment: {e}")
        return json_response(False, str(e), status_code=500)