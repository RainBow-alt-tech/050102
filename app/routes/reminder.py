from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Patient, Reminder
from datetime import datetime, date

reminder = Blueprint('reminder', __name__)

@reminder.route('/reminders')
@login_required
def list():
    today = date.today()
    
    if current_user.is_doctor():
        patients = Patient.query.filter_by(doctor_id=current_user.id).all()
        patient_ids = [p.id for p in patients]
        reminders = Reminder.query.filter(
            (Reminder.user_id == current_user.id) | 
            (Reminder.patient_id.in_(patient_ids))
        ).order_by(Reminder.reminder_date).all()
    else:
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        if patient:
            reminders = Reminder.query.filter(
                (Reminder.user_id == current_user.id) | 
                (Reminder.patient_id == patient.id)
            ).order_by(Reminder.reminder_date).all()
        else:
            reminders = Reminder.query.filter_by(user_id=current_user.id).order_by(Reminder.reminder_date).all()
    
    upcoming = [r for r in reminders if r.reminder_date >= today and not r.is_sent]
    past = [r for r in reminders if r.reminder_date < today or r.is_sent]
    
    return render_template('reminder/list.html', upcoming=upcoming, past=past, today=today)

@reminder.route('/reminder/<int:id>')
@login_required
def detail(id):
    reminder_obj = Reminder.query.get_or_404(id)
    
    if current_user.is_doctor():
        if reminder_obj.user_id != current_user.id:
            patients = Patient.query.filter_by(doctor_id=current_user.id).all()
            patient_ids = [p.id for p in patients]
            if reminder_obj.patient_id not in patient_ids:
                flash('您无权访问此提醒。', 'danger')
                return redirect(url_for('reminder.list'))
    else:
        if reminder_obj.user_id != current_user.id:
            patient = Patient.query.filter_by(user_id=current_user.id).first()
            if not patient or reminder_obj.patient_id != patient.id:
                flash('您无权访问此提醒。', 'danger')
                return redirect(url_for('reminder.list'))
    
    if not reminder_obj.is_read:
        reminder_obj.is_read = True
        db.session.commit()
    
    return render_template('reminder/detail.html', reminder=reminder_obj)

@reminder.route('/reminder/add', methods=['GET', 'POST'])
@login_required
def add():
    if current_user.is_doctor():
        patients = Patient.query.filter_by(doctor_id=current_user.id).all()
    else:
        patients = [Patient.query.filter_by(user_id=current_user.id).first()]
        patients = [p for p in patients if p]
    
    if request.method == 'POST':
        reminder_date_str = request.form.get('reminder_date')
        reminder_time_str = request.form.get('reminder_time')
        
        try:
            reminder_date = datetime.strptime(reminder_date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('提醒日期格式错误。', 'danger')
            return redirect(url_for('reminder.add'))
        
        reminder_time = None
        if reminder_time_str:
            try:
                reminder_time = datetime.strptime(reminder_time_str, '%H:%M').time()
            except ValueError:
                pass
        
        patient_id = request.form.get('patient_id', type=int)
        if patient_id == 0:
            patient_id = None
        
        reminder_obj = Reminder(
            user_id=current_user.id,
            patient_id=patient_id,
            title=request.form.get('title'),
            description=request.form.get('description'),
            reminder_type=request.form.get('reminder_type', 'treatment'),
            reminder_date=reminder_date,
            reminder_time=reminder_time,
            is_recurring=request.form.get('is_recurring') == 'on',
            recurrence_pattern=request.form.get('recurrence_pattern')
        )
        
        db.session.add(reminder_obj)
        db.session.commit()
        
        flash('提醒创建成功！', 'success')
        return redirect(url_for('reminder.detail', id=reminder_obj.id))
    
    return render_template('reminder/form.html', patients=patients)

@reminder.route('/reminder/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    reminder_obj = Reminder.query.get_or_404(id)
    
    if reminder_obj.user_id != current_user.id:
        flash('您无权删除此提醒。', 'danger')
        return redirect(url_for('reminder.list'))
    
    db.session.delete(reminder_obj)
    db.session.commit()
    
    flash('提醒已删除。', 'success')
    return redirect(url_for('reminder.list'))
