from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from app.models import Patient, Assessment, TreatmentRecord, TreatmentTask
import pandas as pd
import plotly
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
from datetime import datetime, timedelta

visualization = Blueprint('visualization', __name__)

@visualization.route('/visualization')
@login_required
def index():
    return render_template('visualization/index.html')

@visualization.route('/api/visualization/patients')
@login_required
def get_patients():
    if not current_user.is_doctor():
        return jsonify({'error': 'Unauthorized'}), 403
    
    patients = Patient.query.filter_by(doctor_id=current_user.id).all()
    
    patient_list = []
    for p in patients:
        patient_list.append({
            'id': p.id,
            'name': p.name
        })
    
    return jsonify({'patients': patient_list})

@visualization.route('/api/visualization/current-patient')
@login_required
def get_current_patient():
    if current_user.is_doctor():
        return jsonify({'error': 'Only for patients'}), 403
    
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    
    if not patient:
        return jsonify({'error': 'No patient record found'}), 404
    
    return jsonify({
        'patient_id': patient.id,
        'name': patient.name
    })

@visualization.route('/api/visualization/progress/<int:patient_id>')
@login_required
def progress_data(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    
    if current_user.is_doctor():
        if patient.doctor_id != current_user.id:
            return jsonify({'error': 'Unauthorized'}), 403
    else:
        if patient.user_id != current_user.id:
            return jsonify({'error': 'Unauthorized'}), 403
    
    assessments = Assessment.query.filter_by(patient_id=patient_id).order_by(Assessment.assessment_date).all()
    
    dates = []
    scores = []
    percentages = []
    
    for a in assessments:
        dates.append(a.assessment_date.strftime('%Y-%m-%d'))
        scores.append(a.score)
        percentages.append(a.get_percentage())
    
    df = pd.DataFrame({
        'date': dates,
        'score': scores,
        'percentage': percentages
    })
    
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    fig.add_trace(
        go.Scatter(x=df['date'], y=df['score'], mode='lines+markers', name='评分',
                  line=dict(color='#1f77b4', width=3),
                  marker=dict(size=10)),
        secondary_y=False,
    )
    
    fig.add_trace(
        go.Scatter(x=df['date'], y=df['percentage'], mode='lines+markers', name='完成率(%)',
                  line=dict(color='#2ca02c', width=3, dash='dot'),
                  marker=dict(size=8)),
        secondary_y=True,
    )
    
    fig.update_layout(
        title='康复进度趋势',
        xaxis_title='日期',
        yaxis_title='评分',
        yaxis2_title='完成率(%)',
        hovermode='x unified',
        template='plotly_white'
    )
    
    graphJSON = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
    
    return jsonify({'graph': graphJSON})

@visualization.route('/api/visualization/treatment_stats/<int:patient_id>')
@login_required
def treatment_stats(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    
    if current_user.is_doctor():
        if patient.doctor_id != current_user.id:
            return jsonify({'error': 'Unauthorized'}), 403
    else:
        if patient.user_id != current_user.id:
            return jsonify({'error': 'Unauthorized'}), 403
    
    records = TreatmentRecord.query.filter_by(patient_id=patient_id).order_by(TreatmentRecord.treatment_date).all()
    
    treatment_types = {}
    pain_levels = []
    dates = []
    
    for r in records:
        if r.treatment_type:
            treatment_types[r.treatment_type] = treatment_types.get(r.treatment_type, 0) + 1
        if r.pain_level is not None:
            pain_levels.append(r.pain_level)
            dates.append(r.treatment_date.strftime('%Y-%m-%d'))
    
    fig1 = go.Figure(data=[go.Bar(
        x=list(treatment_types.keys()),
        y=list(treatment_types.values()),
        marker_color='#1f77b4'
    )])
    
    fig1.update_layout(
        title='治疗类型分布',
        xaxis_title='治疗类型',
        yaxis_title='次数',
        template='plotly_white'
    )
    
    fig2 = go.Figure(data=[go.Scatter(
        x=dates,
        y=pain_levels,
        mode='lines+markers',
        line=dict(color='#ff7f0e', width=2),
        marker=dict(size=8)
    )])
    
    fig2.update_layout(
        title='疼痛水平变化趋势',
        xaxis_title='日期',
        yaxis_title='疼痛水平 (1-10)',
        yaxis=dict(range=[0, 11]),
        template='plotly_white'
    )
    
    graphJSON1 = json.dumps(fig1, cls=plotly.utils.PlotlyJSONEncoder)
    graphJSON2 = json.dumps(fig2, cls=plotly.utils.PlotlyJSONEncoder)
    
    return jsonify({
        'treatment_distribution': graphJSON1,
        'pain_trend': graphJSON2
    })

@visualization.route('/api/visualization/task_completion/<int:patient_id>')
@login_required
def task_completion(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    
    if current_user.is_doctor():
        if patient.doctor_id != current_user.id:
            return jsonify({'error': 'Unauthorized'}), 403
    else:
        if patient.user_id != current_user.id:
            return jsonify({'error': 'Unauthorized'}), 403
    
    from app.models import TreatmentPlan
    
    plans = TreatmentPlan.query.filter_by(patient_id=patient_id).all()
    
    total_tasks = 0
    completed_tasks = 0
    
    for plan in plans:
        tasks = TreatmentTask.query.filter_by(plan_id=plan.id).all()
        total_tasks += len(tasks)
        completed_tasks += sum(1 for t in tasks if t.completed)
    
    if total_tasks > 0:
        completion_rate = (completed_tasks / total_tasks) * 100
        pending_rate = 100 - completion_rate
    else:
        completion_rate = 0
        pending_rate = 0
    
    fig = go.Figure(data=[go.Pie(
        labels=['已完成', '待完成'],
        values=[completion_rate, pending_rate],
        hole=0.4,
        marker_colors=['#2ca02c', '#ff7f0e']
    )])
    
    fig.update_layout(
        title='任务完成率',
        template='plotly_white'
    )
    
    graphJSON = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
    
    return jsonify({
        'graph': graphJSON,
        'total': total_tasks,
        'completed': completed_tasks,
        'pending': total_tasks - completed_tasks,
        'completion_rate': round(completion_rate, 1)
    })
