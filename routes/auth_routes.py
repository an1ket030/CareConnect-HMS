from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from forms import LoginForm, PatientRegisterForm
from models import User, Patient, Role
from extensions import db

auth_bp = Blueprint("auth", __name__, template_folder="../templates/auth")

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        if current_user.role == Role.ADMIN:
            return redirect(url_for("admin.dashboard"))
        elif current_user.role == Role.DOCTOR:
            return redirect(url_for("doctor.dashboard"))
        else:
            return redirect(url_for("patient.dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            flash("Logged in successfully.", "success")
            next_page = request.args.get("next")
            if next_page:
                return redirect(next_page)
            if user.role == Role.ADMIN:
                return redirect(url_for("admin.dashboard"))
            elif user.role == Role.DOCTOR:
                return redirect(url_for("doctor.dashboard"))
            else:
                return redirect(url_for("patient.dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("auth/login.html", form=form)

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("patient.dashboard"))
    form = PatientRegisterForm()
    if form.validate_on_submit():
        existing = User.query.filter_by(email=form.email.data.lower()).first()
        if existing:
            flash("Email already registered.", "warning")
        else:
            user = User(
                username=form.username.data,
                email=form.email.data.lower(),
                role=Role.PATIENT,
            )
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()

            patient = Patient(
                user_id=user.id,
                contact=form.contact.data,
                dob=form.dob.data,
                address=form.address.data,
            )
            db.session.add(patient)
            db.session.commit()

            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form)

@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.", "info")
    return redirect(url_for("auth.login"))
