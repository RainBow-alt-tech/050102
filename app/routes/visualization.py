from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required, current_user
from app.models import Patient, Assessment, TreatmentRecord, TreatmentTask, TreatmentPlan
from functools import wraps
import pandas as pd
import plotly
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
from datetime import datetime, date

visualization = Blueprint('visualization', __name__)

def verify_patient_access(f):
    @wraps(f)
    def decorated_function(patient_id, *args, **kwargs):
        try:
            patient_id = int(patient_id)
        except (TypeError, ValueError):
            return jsonify({
                'success': False,
                'error': 'Invalid patient ID',
                'message': '患者ID格式错误'
            }), 400
        
        patient = Patient.query.get(patient_id)
        
        if not patient:
            return jsonify({
                'success': False,
                'error': 'Patient not found',
                'message': '未找到该患者信息'
            }), 404
        
        if current_user.is_doctor():
            if patient.doctor_id != current_user.id:
                return jsonify({
                    'success': False,
                    'error': 'Access denied',
                    'message': '您无权访问该患者的数据'
                }), 403
        else:
            if patient.user_id != current_user.id:
                return jsonify({
                    'success': False,
                    'error': 'Access denied',
                    'message': '您无权访问该患者的数据'
                }), 403
        
        return f(patient_id, patient, *args, **kwargs)
    
    return decorated_function

def create_empty_figure(title, message="暂无数据"):
    fig = go.Figure()
    
    fig.add_annotation(
        text=message,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(size=16, color="#999")
    )
    
    fig.update_layout(
        title=title,
        template='plotly_white',
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False)
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

@visualization.route('/visualization')
@login_required
def index():
    return render_template('visualization/index.html')

@visualization.route('/api/visualization/patients')
@login_required
def get_patients():
    if not current_user.is_doctor():
        return jsonify({
            'success': False,
            'error': 'Unauthorized',
            'message': '只有医生可以获取患者列表'
        }), 403
    
    try:
        patients = Patient.query.filter_by(doctor_id=current_user.id).all()
        
        patient_list = []
        for p in patients:
            patient_list.append({
                'id': p.id,
                'name': p.name
            })
        
        return jsonify({
            'success': True,
            'patients': patient_list,
            'count': len(patient_list)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Server error',
            'message': '获取患者列表时发生错误'
        }), 500

@visualization.route('/api/visualization/current-patient')
@login_required
def get_current_patient():
    if current_user.is_doctor():
        return jsonify({
            'success': False,
            'error': 'Invalid role',
            'message': '此接口仅限患者用户使用'
        }), 403
    
    try:
        patient = Patient.query.filter_by(user_id=current_user.id).first()
        
        if not patient:
            return jsonify({
                'success': False,
                'error': 'No patient record',
                'message': '未找到您的患者档案，请联系医生'
            }), 404
        
        return jsonify({
            'success': True,
            'patient_id': patient.id,
            'name': patient.name
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Server error',
            'message': '获取患者信息时发生错误'
        }), 500

@visualization.route('/api/visualization/progress/<int:patient_id>')
@login_required
@verify_patient_access
def progress_data(patient_id, patient):
    try:
        assessments = Assessment.query.filter_by(
            patient_id=patient_id
        ).order_by(Assessment.assessment_date).all()
        
        if not assessments:
            return jsonify({
                'success': True,
                'has_data': False,
                'graph': create_empty_figure('康复进度趋势', '暂无评估数据'),
                'message': '该患者暂无评估记录'
            })
        
        dates = []
        scores = []
        percentages = []
        
        for a in assessments:
            dates.append(a.assessment_date.strftime('%Y-%m-%d'))
            scores.append(a.score if a.score is not None else 0)
            percentages.append(a.get_percentage())
        
        df = pd.DataFrame({
            'date': dates,
            'score': scores,
            'percentage': percentages
        })
        
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        
        fig.add_trace(
            go.Scatter(
                x=df['date'], 
                y=df['score'], 
                mode='lines+markers', 
                name='评分',
                line=dict(color='#1f77b4', width=3),
                marker=dict(size=10, line=dict(width=2, color='#FFFFFF'))
            ),
            secondary_y=False,
        )
        
        fig.add_trace(
            go.Scatter(
                x=df['date'], 
                y=df['percentage'], 
                mode='lines+markers', 
                name='完成率(%)',
                line=dict(color='#2ca02c', width=3, dash='dot'),
                marker=dict(size=8, line=dict(width=2, color='#FFFFFF'))
            ),
            secondary_y=True,
        )
        
        fig.update_layout(
            title='康复进度趋势',
            xaxis_title='日期',
            yaxis_title='评分',
            yaxis2_title='完成率(%)',
            hovermode='x unified',
            template='plotly_white',
            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1)
        )
        
        fig.update_yaxes(range=[0, max(df['percentage']) * 1.1 if df['percentage'].max() > 0 else 100], secondary_y=True)
        
        graphJSON = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
        
        return jsonify({
            'success': True,
            'has_data': True,
            'graph': graphJSON,
            'stats': {
                'total_assessments': len(assessments),
                'latest_score': float(scores[-1]) if scores else 0,
                'latest_percentage': float(percentages[-1]) if percentages else 0,
                'trend': 'improving' if len(scores) >= 2 and scores[-1] >= scores[-2] else 'declining' if len(scores) >= 2 else 'stable'
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Server error',
            'message': '获取进度数据时发生错误'
        }), 500

@visualization.route('/api/visualization/treatment_stats/<int:patient_id>')
@login_required
@verify_patient_access
def treatment_stats(patient_id, patient):
    try:
        records = TreatmentRecord.query.filter_by(
            patient_id=patient_id
        ).order_by(TreatmentRecord.treatment_date).all()
        
        treatment_types = {}
        pain_levels = []
        dates = []
        
        for r in records:
            if r.treatment_type:
                treatment_types[r.treatment_type] = treatment_types.get(r.treatment_type, 0) + 1
            if r.pain_level is not None:
                pain_levels.append(r.pain_level)
                dates.append(r.treatment_date.strftime('%Y-%m-%d'))
        
        has_treatment_data = len(treatment_types) > 0
        has_pain_data = len(pain_levels) > 0
        
        if not has_treatment_data and not has_pain_data:
            return jsonify({
                'success': True,
                'has_data': False,
                'treatment_distribution': create_empty_figure('治疗类型分布', '暂无治疗记录'),
                'pain_trend': create_empty_figure('疼痛水平变化趋势', '暂无疼痛记录'),
                'message': '该患者暂无治疗记录'
            })
        
        if has_treatment_data:
            fig1 = go.Figure(data=[go.Bar(
                x=list(treatment_types.keys()),
                y=list(treatment_types.values()),
                marker_color='#1f77b4',
                text=list(treatment_types.values()),
                textposition='auto'
            )])
            
            fig1.update_layout(
                title='治疗类型分布',
                xaxis_title='治疗类型',
                yaxis_title='次数',
                template='plotly_white'
            )
        else:
            fig1_json = create_empty_figure('治疗类型分布', '暂无治疗记录')
        
        if has_pain_data:
            fig2 = go.Figure(data=[go.Scatter(
                x=dates,
                y=pain_levels,
                mode='lines+markers',
                line=dict(color='#ff7f0e', width=3),
                marker=dict(size=10, line=dict(width=2, color='#FFFFFF'))
            )])
            
            fig2.update_layout(
                title='疼痛水平变化趋势',
                xaxis_title='日期',
                yaxis_title='疼痛水平 (1-10)',
                yaxis=dict(range=[0, 11]),
                template='plotly_white'
            )
            
            fig2.add_hline(y=3, line_dash="dash", line_color="green", annotation_text="轻度疼痛")
            fig2.add_hline(y=7, line_dash="dash", line_color="red", annotation_text="重度疼痛")
        else:
            fig2_json = create_empty_figure('疼痛水平变化趋势', '暂无疼痛记录')
        
        graphJSON1 = json.dumps(fig1, cls=plotly.utils.PlotlyJSONEncoder) if has_treatment_data else fig1_json
        graphJSON2 = json.dumps(fig2, cls=plotly.utils.PlotlyJSONEncoder) if has_pain_data else fig2_json
        
        return jsonify({
            'success': True,
            'has_data': True,
            'has_treatment_data': has_treatment_data,
            'has_pain_data': has_pain_data,
            'treatment_distribution': graphJSON1,
            'pain_trend': graphJSON2,
            'stats': {
                'total_treatments': len(records),
                'treatment_types_count': len(treatment_types),
                'avg_pain_level': round(sum(pain_levels) / len(pain_levels), 1) if pain_levels else None,
                'max_pain_level': max(pain_levels) if pain_levels else None,
                'min_pain_level': min(pain_levels) if pain_levels else None
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Server error',
            'message': '获取治疗统计数据时发生错误'
        }), 500

@visualization.route('/api/visualization/task_completion/<int:patient_id>')
@login_required
@verify_patient_access
def task_completion(patient_id, patient):
    try:
        plans = TreatmentPlan.query.filter_by(patient_id=patient_id).all()
        
        total_tasks = 0
        completed_tasks = 0
        active_plans = 0
        completed_plans = 0
        
        for plan in plans:
            if plan.status == 'active':
                active_plans += 1
            else:
                completed_plans += 1
                
            tasks = TreatmentTask.query.filter_by(plan_id=plan.id).all()
            total_tasks += len(tasks)
            completed_tasks += sum(1 for t in tasks if t.completed)
        
        if total_tasks > 0:
            completion_rate = (completed_tasks / total_tasks) * 100
            pending_rate = 100 - completion_rate
        else:
            completion_rate = 0
            pending_rate = 0
        
        has_data = total_tasks > 0
        
        if not has_data:
            return jsonify({
                'success': True,
                'has_data': False,
                'graph': create_empty_figure('任务完成率', '暂无任务数据'),
                'message': '该患者暂无治疗任务'
            })
        
        colors = ['#2ca02c', '#ff7f0e'] if completion_rate > 50 else ['#ff7f0e', '#2ca02c']
        
        fig = go.Figure(data=[go.Pie(
            labels=['已完成', '待完成'],
            values=[completed_tasks, total_tasks - completed_tasks],
            hole=0.4,
            marker_colors=['#2ca02c', '#ff7f0e'],
            textinfo='label+percent',
            textposition='inside',
            textfont=dict(size=14, color='white')
        )])
        
        fig.update_layout(
            title='任务完成率',
            template='plotly_white',
            annotations=[dict(
                text=f'{completion_rate:.1f}%',
                x=0.5, y=0.5,
                font=dict(size=24, color='#333'),
                showarrow=False
            )]
        )
        
        graphJSON = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
        
        return jsonify({
            'success': True,
            'has_data': True,
            'graph': graphJSON,
            'stats': {
                'total': total_tasks,
                'completed': completed_tasks,
                'pending': total_tasks - completed_tasks,
                'completion_rate': round(completion_rate, 1),
                'active_plans': active_plans,
                'completed_plans': completed_plans,
                'total_plans': len(plans)
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Server error',
            'message': '获取任务完成率数据时发生错误'
        }), 500
