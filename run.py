from app import create_app

app = create_app()

if __name__ == "__main__":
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
    app.run(debug=True, host='0.0.0.0', port=5000)