from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Patient, TreatmentPlan, TreatmentTask
from datetime import datetime

treatment = Blueprint('treatment', __name__)

@treatment.route('/treatment/plans')
@login_required
def plans():
    if current_user.is_doctor():
        plans = TreatmentPlan.query.filter_by(doctor_id=current_user.id).all()
    else:
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        plans = TreatmentPlan.query.filter_by(patient_id=patient.id).all() if patient else []
    
    return render_template('treatment/plans.html', plans=plans)

@treatment.route('/treatment/plan/<int:id>')
@login_required
def plan_detail(id):
    plan = TreatmentPlan.query.get_or_404(id)
    
    if current_user.is_doctor():
        if plan.doctor_id != current_user.id:
            flash('您无权访问此治疗方案。', 'danger')
            return redirect(url_for('treatment.plans'))
    
    tasks = TreatmentTask.query.filter_by(plan_id=id).all()
    
    return render_template('treatment/plan_detail.html', plan=plan, tasks=tasks)

@treatment.route('/treatment/plan/add', methods=['GET', 'POST'])
@login_required
def add_plan():
    if not current_user.is_doctor():
        flash('只有医生可以创建治疗方案。', 'danger')
        return redirect(url_for('main.index'))
    
    patients = Patient.query.filter_by(doctor_id=current_user.id).all()
    
    if request.method == 'POST':
        patient_id = request.form.get('patient_id', type=int)
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        
        start_date = datetime.utcnow().date()
        if start_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass
        
        end_date = None
        if end_date_str:
            try:
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass
        
        plan = TreatmentPlan(
            patient_id=patient_id,
            doctor_id=current_user.id,
            title=request.form.get('title'),
            description=request.form.get('description'),
            start_date=start_date,
            end_date=end_date,
            status=request.form.get('status', 'active')
        )
        
        db.session.add(plan)
        db.session.commit()
        
        flash('治疗方案创建成功！', 'success')
        return redirect(url_for('treatment.plan_detail', id=plan.id))
    
    return render_template('treatment/plan_form.html', patients=patients)

@treatment.route('/treatment/plan/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_plan(id):
    plan = TreatmentPlan.query.get_or_404(id)
    
    if not current_user.is_doctor() or plan.doctor_id != current_user.id:
        flash('您无权编辑此治疗方案。', 'danger')
        return redirect(url_for('treatment.plans'))
    
    patients = Patient.query.filter_by(doctor_id=current_user.id).all()
    
    if request.method == 'POST':
        plan.title = request.form.get('title')
        plan.description = request.form.get('description')
        plan.status = request.form.get('status')
        
        start_date_str = request.form.get('start_date')
        if start_date_str:
            try:
                plan.start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass
        
        end_date_str = request.form.get('end_date')
        if end_date_str:
            try:
                plan.end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            except ValueError:
                plan.end_date = None
        
        db.session.commit()
        flash('治疗方案已更新。', 'success')
        return redirect(url_for('treatment.plan_detail', id=id))
    
    return render_template('treatment/plan_form.html', plan=plan, patients=patients, edit=True)

@treatment.route('/treatment/plan/<int:plan_id>/task/add', methods=['GET', 'POST'])
@login_required
def add_task(plan_id):
    plan = TreatmentPlan.query.get_or_404(plan_id)
    
    if not current_user.is_doctor() or plan.doctor_id != current_user.id:
        flash('您无权为此方案添加任务。', 'danger')
        return redirect(url_for('treatment.plans'))
    
    if request.method == 'POST':
        scheduled_date_str = request.form.get('scheduled_date')
        scheduled_date = None
        if scheduled_date_str:
            try:
                scheduled_date = datetime.strptime(scheduled_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass
        
        task = TreatmentTask(
            plan_id=plan_id,
            title=request.form.get('title'),
            description=request.form.get('description'),
            frequency=request.form.get('frequency'),
            duration=request.form.get('duration'),
            scheduled_date=scheduled_date
        )
        
        db.session.add(task)
        db.session.commit()
        
        flash('治疗任务添加成功！', 'success')
        return redirect(url_for('treatment.plan_detail', id=plan_id))
    
    return render_template('treatment/task_form.html', plan=plan)

@treatment.route('/treatment/task/<int:id>/complete', methods=['POST'])
@login_required
def complete_task(id):
    task = TreatmentTask.query.get_or_404(id)
    plan = TreatmentPlan.query.get(task.plan_id)
    
    if current_user.is_doctor():
        if plan.doctor_id != current_user.id:
            flash('您无权完成此任务。', 'danger')
            return redirect(url_for('treatment.plans'))
    else:
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        if not patient or plan.patient_id != patient.id:
            flash('您无权完成此任务。', 'danger')
            return redirect(url_for('treatment.plans'))
    
    task.completed = True
    task.completed_at = datetime.utcnow()
    task.notes = request.form.get('notes')
    
    db.session.commit()
    flash('任务已标记为完成。', 'success')
    return redirect(url_for('treatment.plan_detail', id=plan.id))
