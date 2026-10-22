from .auth_routes import auth_bp
from .admin_routes import admin_bp
from .examiner_routes import examiner_bp
from .student_routes import student_bp

def register_blueprints(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(examiner_bp)
    app.register_blueprint(student_bp)
