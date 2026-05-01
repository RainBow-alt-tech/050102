from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models import Patient, TreatmentPlan, Assessment, Reminder
from datetime import date

main = Blueprint('main', __name__)

@main.route('/')
@main.route('/index')
@login_required
def index():
    today = date.today()
    
    if current_user.is_doctor():
        patients_count = Patient.query.filter_by(doctor_id=current_user.id).count()
        active_plans = TreatmentPlan.query.filter_by(doctor_id=current_user.id, status='active').count()
        recent_assessments = Assessment.query.filter_by(doctor_id=current_user.id).order_by(Assessment.assessment_date.desc()).limit(5).all()
        upcoming_reminders = Reminder.query.filter_by(user_id=current_user.id, is_sent=False).order_by(Reminder.reminder_date).limit(5).all()
    else:
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        patients_count = 1 if patient else 0
        active_plans = TreatmentPlan.query.filter_by(patient_id=patient.id, status='active').count() if patient else 0
        recent_assessments = Assessment.query.filter_by(patient_id=patient.id).order_by(Assessment.assessment_date.desc()).limit(5).all() if patient else []
        upcoming_reminders = Reminder.query.filter_by(user_id=current_user.id, is_sent=False).order_by(Reminder.reminder_date).limit(5).all()
    
    return render_template('main/index.html', 
                          patients_count=patients_count,
                          active_plans=active_plans,
                          recent_assessments=recent_assessments,
                          upcoming_reminders=upcoming_reminders,
                          today=today)
