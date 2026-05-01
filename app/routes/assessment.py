from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Patient, Assessment
from datetime import datetime

assessment = Blueprint('assessment', __name__)

@assessment.route('/assessments')
@login_required
def list():
    if current_user.is_doctor():
        assessments = Assessment.query.filter_by(doctor_id=current_user.id).order_by(Assessment.assessment_date.desc()).all()
    else:
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        assessments = Assessment.query.filter_by(patient_id=patient.id).order_by(Assessment.assessment_date.desc()).all() if patient else []
    
    return render_template('assessment/list.html', assessments=assessments)

@assessment.route('/assessment/<int:id>')
@login_required
def detail(id):
    assessment_obj = Assessment.query.get_or_404(id)
    
    if current_user.is_doctor():
        if assessment_obj.doctor_id != current_user.id:
            flash('您无权访问此评估记录。', 'danger')
            return redirect(url_for('assessment.list'))
    
    return render_template('assessment/detail.html', assessment=assessment_obj)

@assessment.route('/assessment/add', methods=['GET', 'POST'])
@login_required
def add():
    if not current_user.is_doctor():
        flash('只有医生可以添加评估记录。', 'danger')
        return redirect(url_for('main.index'))
    
    patients = Patient.query.filter_by(doctor_id=current_user.id).all()
    
    if request.method == 'POST':
        patient_id = request.form.get('patient_id', type=int)
        assessment_date_str = request.form.get('assessment_date')
        
        assessment_date = datetime.utcnow().date()
        if assessment_date_str:
            try:
                assessment_date = datetime.strptime(assessment_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass
        
        score = request.form.get('score', type=float)
        max_score = request.form.get('max_score', type=float, default=100.0)
        
        assessment_obj = Assessment(
            patient_id=patient_id,
            doctor_id=current_user.id,
            assessment_date=assessment_date,
            assessment_type=request.form.get('assessment_type'),
            score=score,
            max_score=max_score,
            description=request.form.get('description'),
            findings=request.form.get('findings'),
            recommendations=request.form.get('recommendations')
        )
        
        db.session.add(assessment_obj)
        db.session.commit()
        
        flash('评估记录添加成功！', 'success')
        return redirect(url_for('assessment.detail', id=assessment_obj.id))
    
    return render_template('assessment/form.html', patients=patients)

@assessment.route('/assessment/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit(id):
    assessment_obj = Assessment.query.get_or_404(id)
    
    if not current_user.is_doctor() or assessment_obj.doctor_id != current_user.id:
        flash('您无权编辑此评估记录。', 'danger')
        return redirect(url_for('assessment.list'))
    
    patients = Patient.query.filter_by(doctor_id=current_user.id).all()
    
    if request.method == 'POST':
        assessment_obj.assessment_type = request.form.get('assessment_type')
        assessment_obj.score = request.form.get('score', type=float)
        assessment_obj.max_score = request.form.get('max_score', type=float, default=100.0)
        assessment_obj.description = request.form.get('description')
        assessment_obj.findings = request.form.get('findings')
        assessment_obj.recommendations = request.form.get('recommendations')
        
        assessment_date_str = request.form.get('assessment_date')
        if assessment_date_str:
            try:
                assessment_obj.assessment_date = datetime.strptime(assessment_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass
        
        db.session.commit()
        flash('评估记录已更新。', 'success')
        return redirect(url_for('assessment.detail', id=id))
    
    return render_template('assessment/form.html', assessment=assessment_obj, patients=patients, edit=True)
