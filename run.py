from app import create_app, db
from app.models import User, Patient, TreatmentPlan, TreatmentTask, TreatmentRecord, Assessment, Reminder

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Patient': Patient,
        'TreatmentPlan': TreatmentPlan,
        'TreatmentTask': TreatmentTask,
        'TreatmentRecord': TreatmentRecord,
        'Assessment': Assessment,
        'Reminder': Reminder
    }

@app.cli.command()
def init_db():
    db.create_all()
    print('数据库初始化完成！')

@app.cli.command()
def create_test_data():
    doctor = User.query.filter_by(username='doctor').first()
    if not doctor:
        doctor = User(
            username='doctor',
            email='doctor@example.com',
            role='doctor',
            name='张医生',
            phone='13800138001'
        )
        doctor.set_password('123456')
        db.session.add(doctor)
    
    patient = User.query.filter_by(username='patient').first()
    if not patient:
        patient = User(
            username='patient',
            email='patient@example.com',
            role='patient',
            name='李患者',
            phone='13800138002'
        )
        patient.set_password('123456')
        db.session.add(patient)
    
    db.session.commit()
    
    patient_record = Patient.query.filter_by(name='李患者').first()
    if not patient_record:
        from datetime import date
        patient_record = Patient(
            name='李患者',
            gender='男',
            birth_date=date(1990, 5, 15),
            phone='13800138002',
            email='patient@example.com',
            diagnosis='膝关节术后康复',
            medical_history='高血压',
            doctor_id=doctor.id
        )
        db.session.add(patient_record)
        db.session.commit()
    
    print('测试数据创建完成！')
    print('医生账号: doctor / 123456')
    print('患者账号: patient / 123456')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
