from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Patient, TreatmentRecord
from datetime import datetime, date

patient = Blueprint('patient', __name__)

@patient.route('/patients')
@login_required
def list():
    if current_user.is_doctor():
        patients = Patient.query.filter_by(doctor_id=current_user.id).all()
    else:
        patients = Patient.query.filter_by(user_id=current_user.id).all()
    
    return render_template('patient/list.html', patients=patients, today=date.today())

@patient.route('/patient/<int:id>')
@login_required
def detail(id):
    patient_obj = Patient.query.get_or_404(id)
    
    if current_user.is_doctor():
        if patient_obj.doctor_id != current_user.id:
            flash('您无权访问此患者信息。', 'danger')
            return redirect(url_for('patient.list'))
    else:
        if patient_obj.user_id != current_user.id:
            flash('您无权访问此患者信息。', 'danger')
            return redirect(url_for('patient.list'))
    
    treatment_records = TreatmentRecord.query.filter_by(patient_id=id).order_by(TreatmentRecord.treatment_date.desc()).all()
    
    return render_template('patient/detail.html', patient=patient_obj, treatment_records=treatment_records)

@patient.route('/patient/add', methods=['GET', 'POST'])
@login_required
def add():
    if not current_user.is_doctor():
        flash('只有医生可以添加患者。', 'danger')
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        birth_date_str = request.form.get('birth_date')
        birth_date = None
        if birth_date_str:
            try:
                birth_date = datetime.strptime(birth_date_str, '%Y-%m-%d').date()
            except ValueError:
                flash('出生日期格式错误。', 'danger')
                return redirect(url_for('patient.add'))
        
        patient_obj = Patient(
            name=request.form.get('name'),
            gender=request.form.get('gender'),
            birth_date=birth_date,
            phone=request.form.get('phone'),
            email=request.form.get('email'),
            id_card=request.form.get('id_card'),
            address=request.form.get('address'),
            medical_history=request.form.get('medical_history'),
            allergy_history=request.form.get('allergy_history'),
            diagnosis=request.form.get('diagnosis'),
            doctor_id=current_user.id
        )
        
        db.session.add(patient_obj)
        db.session.commit()
        
        flash('患者添加成功！', 'success')
        return redirect(url_for('patient.detail', id=patient_obj.id))
    
    return render_template('patient/form.html')

@patient.route('/patient/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    patient_obj = Patient.query.get_or_404(id)
    
    if current_user.is_doctor():
        if patient_obj.doctor_id != current_user.id:
            flash('您无权编辑此患者信息。', 'danger')
            return redirect(url_for('patient.list'))
    else:
        flash('只有医生可以编辑患者信息。', 'danger')
        return redirect(url_for('patient.detail', id=id))
    
    if request.method == 'POST':
        patient_obj.name = request.form.get('name')
        patient_obj.gender = request.form.get('gender')
        patient_obj.phone = request.form.get('phone')
        patient_obj.email = request.form.get('email')
        patient_obj.id_card = request.form.get('id_card')
        patient_obj.address = request.form.get('address')
        patient_obj.medical_history = request.form.get('medical_history')
        patient_obj.allergy_history = request.form.get('allergy_history')
        patient_obj.diagnosis = request.form.get('diagnosis')
        
        birth_date_str = request.form.get('birth_date')
        if birth_date_str:
            try:
                patient_obj.birth_date = datetime.strptime(birth_date_str, '%Y-%m-%d').date()
            except ValueError:
                flash('出生日期格式错误。', 'danger')
                return redirect(url_for('patient.edit', id=id))
        
        db.session.commit()
        flash('患者信息已更新。', 'success')
        return redirect(url_for('patient.detail', id=id))
    
    return render_template('patient/form.html', patient=patient_obj, edit=True)

@patient.route('/patient/<int:id>/record/add', methods=['GET', 'POST'])
@login_required
def add_record(id):
    patient_obj = Patient.query.get_or_404(id)
    
    if current_user.is_doctor():
        if patient_obj.doctor_id != current_user.id:
            flash('您无权为此患者添加治疗记录。', 'danger')
            return redirect(url_for('patient.list'))
    else:
        flash('只有医生可以添加治疗记录。', 'danger')
        return redirect(url_for('patient.detail', id=id))
    
    if request.method == 'POST':
        treatment_date_str = request.form.get('treatment_date')
        treatment_date = datetime.utcnow().date()
        if treatment_date_str:
            try:
                treatment_date = datetime.strptime(treatment_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass
        
        record = TreatmentRecord(
            patient_id=id,
            doctor_id=current_user.id,
            treatment_date=treatment_date,
            treatment_type=request.form.get('treatment_type'),
            description=request.form.get('description'),
            duration=request.form.get('duration', type=int),
            pain_level=request.form.get('pain_level', type=int),
            patient_response=request.form.get('patient_response'),
            doctor_notes=request.form.get('doctor_notes')
        )
        
        db.session.add(record)
        db.session.commit()
        
        flash('治疗记录已添加。', 'success')
        return redirect(url_for('patient.detail', id=id))
    
    return render_template('patient/record_form.html', patient=patient_obj)
