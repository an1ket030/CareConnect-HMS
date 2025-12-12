from flask_wtf import FlaskForm
from wtforms import (StringField, PasswordField, SubmitField, TextAreaField,
                     BooleanField, SelectField, DateField, TimeField, HiddenField)
from wtforms.validators import DataRequired, Email, Length, Optional

class LoginForm(FlaskForm):
    # Accepts any non-empty string for login to allow local domains like 'admin@hospital.local'
    email = StringField("Email", validators=[DataRequired(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6)])
    remember = BooleanField("Remember me")
    submit = SubmitField("Login")

class PatientRegisterForm(FlaskForm):
    username = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6)])
    contact = StringField("Contact Number", validators=[Optional(), Length(max=30)])
    dob = DateField("Date of Birth", validators=[Optional()])
    address = TextAreaField("Address", validators=[Optional(), Length(max=255)])
    submit = SubmitField("Register")

class DoctorForm(FlaskForm):
    username = StringField("Doctor Name", validators=[DataRequired()])
    email = StringField("Email", validators=[DataRequired(), Email()])
    specialization = StringField("Specialization", validators=[DataRequired()])
    department_id = SelectField("Department", coerce=int, validators=[Optional()])
    is_active = BooleanField("Active", default=True)
    submit = SubmitField("Save")

class DepartmentForm(FlaskForm):
    name = StringField("Department Name", validators=[DataRequired()])
    description = TextAreaField("Description", validators=[Optional()])
    submit = SubmitField("Save")

class SearchForm(FlaskForm):
    q = StringField("Search", validators=[Optional()])
    submit = SubmitField("Search")

class AppointmentForm(FlaskForm):
    doctor_id = SelectField("Doctor", coerce=int, validators=[DataRequired()])
    date = DateField("Date", validators=[DataRequired()])
    time = TimeField("Time", validators=[DataRequired()])
    submit = SubmitField("Book Appointment")

class TreatmentForm(FlaskForm):
    diagnosis = TextAreaField("Diagnosis", validators=[Optional()])
    prescription = TextAreaField("Prescription", validators=[Optional()])
    notes = TextAreaField("Notes", validators=[Optional()])
    submit = SubmitField("Save Treatment")

class AvailabilityForm(FlaskForm):
    # JSON stored via JS, but we keep a hidden field for posting serialized availability
    availability_json = HiddenField("Availability JSON")
    submit = SubmitField("Save Availability")

class PatientProfileForm(FlaskForm):
    username = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    contact = StringField("Contact Number", validators=[Optional(), Length(max=30)])
    dob = DateField("Date of Birth", validators=[Optional()])
    address = TextAreaField("Address", validators=[Optional(), Length(max=255)])
    submit = SubmitField("Update Profile")
