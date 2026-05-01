from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = '请先登录以访问此页面。'

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    db.init_app(app)
    login_manager.init_app(app)
    
    from app.routes.auth import auth as auth_blueprint
    app.register_blueprint(auth_blueprint)
    
    from app.routes.main import main as main_blueprint
    app.register_blueprint(main_blueprint)
    
    from app.routes.patient import patient as patient_blueprint
    app.register_blueprint(patient_blueprint)
    
    from app.routes.treatment import treatment as treatment_blueprint
    app.register_blueprint(treatment_blueprint)
    
    from app.routes.assessment import assessment as assessment_blueprint
    app.register_blueprint(assessment_blueprint)
    
    from app.routes.reminder import reminder as reminder_blueprint
    app.register_blueprint(reminder_blueprint)
    
    from app.routes.visualization import visualization as visualization_blueprint
    app.register_blueprint(visualization_blueprint)
    
    with app.app_context():
        db.create_all()
    
    return app

from app import models
