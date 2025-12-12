from datetime import date
import json
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from extensions import db
from models import Doctor, Patient, Appointment, Department, Treatment, Role
from forms import AppointmentForm, PatientProfileForm
from utils import next_seven_days, parse_availability_json

patient_bp = Blueprint("patient", __name__, template_folder="../templates/patient")

def patient_required(view_func):
    from functools import wraps
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != Role.PATIENT:
            flash("Patient access required.", "danger")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)
    return wrapper

def get_current_patient():
    return Patient.query.filter_by(user_id=current_user.id).first()

def is_slot_available(doctor_id, date_obj, time_obj):
    conflict = Appointment.query.filter(
        Appointment.doctor_id == doctor_id,
        Appointment.date == date_obj,
        Appointment.time == time_obj,
        Appointment.status != "Cancelled"
    ).first()
    return conflict is None

@patient_bp.route("/dashboard")
@login_required
@patient_required
def dashboard():
    patient = get_current_patient()
    departments = Department.query.order_by(Department.name).all()
    doctors = Doctor.query.filter_by(is_active=True).all()
    upcoming = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.date >= date.today()
    ).order_by(Appointment.date, Appointment.time).all()
    past = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.date < date.today()
    ).order_by(Appointment.date.desc(), Appointment.time.desc()).limit(5).all()
    return render_template(
        "patient/dashboard.html",
        patient=patient,
        departments=departments,
        doctors=doctors,
        upcoming=upcoming,
        past=past,
        next_seven_days=next_seven_days()
    )

@patient_bp.route("/appointments")
@login_required
@patient_required
def appointments():
    patient = get_current_patient()
    status = request.args.get("status")
    query = Appointment.query.filter_by(patient_id=patient.id).order_by(
        Appointment.date.desc(), Appointment.time.desc()
    )
    if status:
        query = query.filter_by(status=status)
    appointments = query.all()
    return render_template("patient/appointments.html", appointments=appointments, status=status)

@patient_bp.route("/appointments/book", methods=["GET", "POST"])
@login_required
@patient_required
def book_appointment():
    patient = get_current_patient()
    form = AppointmentForm()
    form.doctor_id.choices = [
        (d.id, f"Dr. {d.user.username} ({d.specialization})")
        for d in Doctor.query.filter_by(is_active=True).order_by(Doctor.id).all()
    ]
    if form.validate_on_submit():
        doctor_id = form.doctor_id.data
        date_obj = form.date.data
        time_obj = form.time.data
        if not is_slot_available(doctor_id, date_obj, time_obj):
            flash("Selected slot is already booked for this doctor. Choose another time.", "danger")
        else:
            appt = Appointment(
                doctor_id=doctor_id,
                patient_id=patient.id,
                date=date_obj,
                time=time_obj,
                status="Booked"
            )
            db.session.add(appt)
            db.session.commit()
            flash("Appointment booked successfully.", "success")
            return redirect(url_for("patient.appointments"))
    return render_template("patient/book_appointment.html", form=form)

@patient_bp.route("/appointments/<int:appointment_id>/cancel", methods=["POST"])
@login_required
@patient_required
def cancel_appointment(appointment_id):
    patient = get_current_patient()
    appointment = Appointment.query.filter_by(id=appointment_id, patient_id=patient.id).first_or_404()
    if appointment.status == "Cancelled":
        flash("Appointment already cancelled.", "info")
    else:
        appointment.status = "Cancelled"
        db.session.commit()
        flash("Appointment cancelled.", "success")
    return redirect(url_for("patient.appointments"))

@patient_bp.route("/appointments/<int:appointment_id>/reschedule", methods=["GET", "POST"])
@login_required
@patient_required
def reschedule_appointment(appointment_id):
    patient = get_current_patient()
    appointment = Appointment.query.filter_by(id=appointment_id, patient_id=patient.id).first_or_404()
    form = AppointmentForm(
        doctor_id=appointment.doctor_id,
        date=appointment.date,
        time=appointment.time
    )
    form.doctor_id.choices = [
        (d.id, f"Dr. {d.user.username} ({d.specialization})")
        for d in Doctor.query.filter_by(is_active=True).order_by(Doctor.id).all()
    ]
    if form.validate_on_submit():
        doctor_id = form.doctor_id.data
        date_obj = form.date.data
        time_obj = form.time.data
        if not is_slot_available(doctor_id, date_obj, time_obj):
            flash("Selected slot is already booked for this doctor.", "danger")
        else:
            appointment.doctor_id = doctor_id
            appointment.date = date_obj
            appointment.time = time_obj
            appointment.status = "Booked"
            db.session.commit()
            flash("Appointment rescheduled.", "success")
            return redirect(url_for("patient.appointments"))
    return render_template("patient/reschedule_appointment.html", form=form, appointment=appointment)

@patient_bp.route("/profile", methods=["GET", "POST"])
@login_required
@patient_required
def profile():
    patient = get_current_patient()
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
        flash("Profile updated.", "success")
        return redirect(url_for("patient.profile"))
    return render_template("patient/profile.html", form=form, patient=patient)
