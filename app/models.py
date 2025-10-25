from datetime import datetime, date
from app import db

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
    date = db.Column(db.Date, default=date.today)
    status = db.Column(db.String(50))

class HeroImage(db.Model):
    __tablename__ = "HeroImages"
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False, unique=True)
    alt_text = db.Column(db.String(255), nullable=True)
    display_order = db.Column(db.Integer, default=0)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    @property
    def url(self):
        from flask import url_for
        return url_for('static', filename=f'img/hero/{self.filename}')