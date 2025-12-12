from flask import Blueprint, jsonify, request
from models import Doctor, Appointment, Patient, Treatment
from extensions import db

api_bp = Blueprint("api", __name__)

@api_bp.get("/doctors")
def api_doctors():
    specialization = request.args.get("specialization")
    query = Doctor.query.filter_by(is_active=True)
    if specialization:
        query = query.filter(Doctor.specialization.ilike(f"%{specialization}%"))
    doctors = query.all()
    return jsonify([
        {
            "id": d.id,
            "name": d.user.username,
            "specialization": d.specialization,
            "department": d.department.name if d.department else None
        } for d in doctors
    ])

@api_bp.get("/patients/<int:patient_id>/history")
def api_patient_history(patient_id):
    appointments = Appointment.query.filter_by(patient_id=patient_id).all()
    data = []
    for a in appointments:
        treatment = a.treatment
        data.append({
            "appointment_id": a.id,
            "doctor": a.doctor.user.username,
            "date": a.date.isoformat(),
            "time": a.time.strftime("%H:%M"),
            "status": a.status,
            "diagnosis": treatment.diagnosis if treatment else None,
            "prescription": treatment.prescription if treatment else None,
        })
    return jsonify(data)
