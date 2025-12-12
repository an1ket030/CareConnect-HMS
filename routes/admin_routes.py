from datetime import date
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from extensions import db
from models import User, Doctor, Patient, Appointment, Department, Role
from forms import DoctorForm, DepartmentForm, SearchForm

admin_bp = Blueprint("admin", __name__, template_folder="../templates/admin")

def admin_required(view_func):
    from functools import wraps
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != Role.ADMIN:
            flash("Admin access required.", "danger")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)
    return wrapper

@admin_bp.route("/dashboard")
@login_required
@admin_required
def dashboard():
    total_doctors = Doctor.query.count()
    total_patients = Patient.query.count()
    total_appointments = Appointment.query.count()
    upcoming_appointments = Appointment.query.filter(
        Appointment.status == "Booked",
        Appointment.date >= date.today()
    ).order_by(Appointment.date, Appointment.time).limit(8).all()

    # For ChartJS: appointments per department
    dept_stats = db.session.query(
        Department.name,
        db.func.count(Appointment.id)
    ).join(Doctor, Doctor.department_id == Department.id)     .join(Appointment, Appointment.doctor_id == Doctor.id)     .group_by(Department.name).all()

    departments = [d[0] for d in dept_stats]
    counts = [d[1] for d in dept_stats]

    return render_template(
        "admin/dashboard.html",
        total_doctors=total_doctors,
        total_patients=total_patients,
        total_appointments=total_appointments,
        upcoming_appointments=upcoming_appointments,
        chart_labels=departments,
        chart_values=counts
    )

@admin_bp.route("/doctors")
@login_required
@admin_required
def doctors():
    doctors = Doctor.query.all()
    return render_template("admin/manage_doctors.html", doctors=doctors)

@admin_bp.route("/doctors/add", methods=["GET", "POST"])
@login_required
@admin_required
def add_doctor():
    form = DoctorForm()
    form.department_id.choices = [(0, "Select department")] + [
        (d.id, d.name) for d in Department.query.order_by(Department.name).all()
    ]
    if form.validate_on_submit():
        # create user
        user = User(
            username=form.username.data,
            email=form.email.data.lower(),
            role=Role.DOCTOR,
        )
        # default password: doctor123 (should be changed by doctor)
        user.set_password("doctor123")
        db.session.add(user)
        db.session.commit()

        doctor = Doctor(
            user_id=user.id,
            specialization=form.specialization.data,
            department_id=form.department_id.data or None,
            is_active=form.is_active.data
        )
        db.session.add(doctor)
        db.session.commit()
        flash("Doctor profile created. Default password is 'doctor123'.", "success")
        return redirect(url_for("admin.doctors"))
    return render_template("admin/edit_doctor.html", form=form, title="Add Doctor")

@admin_bp.route("/doctors/<int:doctor_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    form = DoctorForm(
        username=doctor.user.username,
        email=doctor.user.email,
        specialization=doctor.specialization,
        department_id=doctor.department_id or 0,
        is_active=doctor.is_active
    )
    form.department_id.choices = [(0, "Select department")] + [
        (d.id, d.name) for d in Department.query.order_by(Department.name).all()
    ]
    if form.validate_on_submit():
        doctor.user.username = form.username.data
        doctor.user.email = form.email.data.lower()
        doctor.specialization = form.specialization.data
        doctor.department_id = form.department_id.data or None
        doctor.is_active = form.is_active.data
        db.session.commit()
        flash("Doctor updated successfully.", "success")
        return redirect(url_for("admin.doctors"))
    return render_template("admin/edit_doctor.html", form=form, title="Edit Doctor")

@admin_bp.route("/doctors/<int:doctor_id>/toggle", methods=["POST"])
@login_required
@admin_required
def toggle_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    doctor.is_active = not doctor.is_active
    db.session.commit()
    flash("Doctor status updated.", "info")
    return redirect(url_for("admin.doctors"))

@admin_bp.route("/patients")
@login_required
@admin_required
def patients():
    patients = Patient.query.all()
    return render_template("admin/manage_patients.html", patients=patients)

@admin_bp.route("/patients/<int:patient_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_patient(patient_id):
    from forms import PatientProfileForm
    patient = Patient.query.get_or_404(patient_id)
    form = PatientProfileForm(
        username=patient.user.username,
        contact=patient.contact,
        dob=patient.dob,
        address=patient.address
    )
    if form.validate_on_submit():
        patient.user.username = form.username.data
        patient.contact = form.contact.data
        patient.dob = form.dob.data
        patient.address = form.address.data
        db.session.commit()
        flash("Patient updated.", "success")
        return redirect(url_for("admin.patients"))
    return render_template("admin/edit_patient.html", form=form, patient=patient)

@admin_bp.route("/appointments")
@login_required
@admin_required
def appointments():
    status = request.args.get("status")
    query = Appointment.query.order_by(Appointment.date.desc(), Appointment.time.desc())
    if status:
        query = query.filter_by(status=status)
    appointments = query.all()
    return render_template("admin/manage_appointments.html", appointments=appointments, status=status)

@admin_bp.route("/search", methods=["GET", "POST"])
@login_required
@admin_required
def search():
    form = SearchForm()
    patients = []
    doctors = []
    if form.validate_on_submit():
        q = f"%{form.q.data.lower()}%"
        patients = Patient.query.join(User).filter(
            db.func.lower(User.username).like(q) |
            db.func.lower(User.email).like(q) |
            db.func.lower(Patient.contact).like(q)
        ).all()
        doctors = Doctor.query.join(User).filter(
            db.func.lower(User.username).like(q) |
            db.func.lower(User.email).like(q) |
            db.func.lower(Doctor.specialization).like(q)
        ).all()
    return render_template("admin/search.html", form=form, patients=patients, doctors=doctors)

@admin_bp.route("/departments", methods=["GET", "POST"])
@login_required
@admin_required
def departments():
    form = DepartmentForm()
    departments = Department.query.order_by(Department.name).all()
    if form.validate_on_submit():
        dept = Department(name=form.name.data, description=form.description.data)
        db.session.add(dept)
        db.session.commit()
        flash("Department added.", "success")
        return redirect(url_for("admin.departments"))
    return render_template("admin/departments.html", form=form, departments=departments)
