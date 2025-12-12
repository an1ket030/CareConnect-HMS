from datetime import date, datetime
import json
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from extensions import db
from models import Doctor, Patient, Appointment, Treatment, Role
from forms import TreatmentForm, AvailabilityForm
from utils import next_seven_days, parse_availability_json, serialize_availability

doctor_bp = Blueprint("doctor", __name__, template_folder="../templates/doctor")

def doctor_required(view_func):
    from functools import wraps
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != Role.DOCTOR:
            flash("Doctor access required.", "danger")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)
    return wrapper

def get_current_doctor():
    return Doctor.query.filter_by(user_id=current_user.id).first()

@doctor_bp.route("/dashboard")
@login_required
@doctor_required
def dashboard():
    doctor = get_current_doctor()
    if not doctor:
        flash("Doctor profile not found. Contact admin.", "danger")
        return redirect(url_for("auth.login"))
    today = date.today()
    upcoming = Appointment.query.filter(
        Appointment.doctor_id == doctor.id,
        Appointment.date >= today
    ).order_by(Appointment.date, Appointment.time).all()

    # distinct patients assigned
    patient_ids = {a.patient_id for a in upcoming}
    patients = Patient.query.filter(Patient.id.in_(patient_ids)).all() if patient_ids else []
    return render_template("doctor/dashboard.html", doctor=doctor, upcoming=upcoming, patients=patients)

@doctor_bp.route("/appointments")
@login_required
@doctor_required
def appointments():
    doctor = get_current_doctor()
    status = request.args.get("status")
    query = Appointment.query.filter_by(doctor_id=doctor.id).order_by(
        Appointment.date.desc(), Appointment.time.desc()
    )
    if status:
        query = query.filter_by(status=status)
    appointments = query.all()
    return render_template("doctor/appointments.html", doctor=doctor, appointments=appointments, status=status)

@doctor_bp.route("/appointments/<int:appointment_id>/status", methods=["POST"])
@login_required
@doctor_required
def update_status(appointment_id):
    doctor = get_current_doctor()
    appointment = Appointment.query.filter_by(id=appointment_id, doctor_id=doctor.id).first_or_404()
    new_status = request.form.get("status")
    if new_status not in ["Completed", "Cancelled", "Booked"]:
        flash("Invalid status.", "danger")
    else:
        appointment.status = new_status
        db.session.commit()
        flash(f"Appointment marked as {new_status}.", "success")
    return redirect(url_for("doctor.appointments"))

@doctor_bp.route("/appointments/<int:appointment_id>/treatment", methods=["GET", "POST"])
@login_required
@doctor_required
def treatment(appointment_id):
    doctor = get_current_doctor()
    appointment = Appointment.query.filter_by(id=appointment_id, doctor_id=doctor.id).first_or_404()
    treatment = appointment.treatment
    form = TreatmentForm(obj=treatment)
    if form.validate_on_submit():
        if not treatment:
            treatment = Treatment(appointment_id=appointment.id)
            db.session.add(treatment)
        treatment.diagnosis = form.diagnosis.data
        treatment.prescription = form.prescription.data
        treatment.notes = form.notes.data
        appointment.status = "Completed"
        db.session.commit()
        flash("Treatment details saved.", "success")
        return redirect(url_for("doctor.appointments"))
    return render_template("doctor/treatment.html", appointment=appointment, form=form)

@doctor_bp.route("/patients")
@login_required
@doctor_required
def patients():
    doctor = get_current_doctor()
    # patients who ever had an appointment with this doctor
    appointments = Appointment.query.filter_by(doctor_id=doctor.id).all()
    patient_ids = {a.patient_id for a in appointments}
    patients = Patient.query.filter(Patient.id.in_(patient_ids)).all() if patient_ids else []
    return render_template("doctor/patients.html", patients=patients, doctor=doctor)

@doctor_bp.route("/patients/<int:patient_id>/history")
@login_required
@doctor_required
def patient_history(patient_id):
    doctor = get_current_doctor()
    # all appointments between this doctor and patient
    appointments = Appointment.query.filter_by(
        doctor_id=doctor.id,
        patient_id=patient_id
    ).order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    patient = appointments[0].patient if appointments else None
    return render_template("doctor/patient_history.html", doctor=doctor, patient=patient, appointments=appointments)

@doctor_bp.route("/availability", methods=["GET", "POST"])
@login_required
@doctor_required
def availability():
    doctor = get_current_doctor()
    form = AvailabilityForm()
    days = next_seven_days()
    availability = parse_availability_json(doctor.availability_json)

    if form.validate_on_submit():
        try:
            parsed = json.loads(form.availability_json.data)
            doctor.availability_json = serialize_availability(parsed)
            db.session.commit()
            flash("Availability updated.", "success")
            return redirect(url_for("doctor.availability"))
        except Exception:
            flash("Invalid availability data.", "danger")

    return render_template("doctor/availability.html", doctor=doctor, form=form, days=days, availability=availability)
