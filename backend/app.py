import os
from datetime import datetime, date
from flask import Flask, render_template, request, jsonify, send_from_directory, g
from flask_cors import CORS

from config import Config, DevelopmentConfig
from models import (
    db, User, ExaminerProfile, Course, Examination, ExaminationRubric,
    ExaminationSlot, Booking, Evaluation, RubricScore, ExportTask
)
from auth import (
    generate_auth_token, get_current_user, login_required, roles_required
)
def create_app(config_class=DevelopmentConfig):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(base_dir) if os.path.exists(os.path.join(os.path.dirname(base_dir), 'frontend')) else base_dir
    template_dir = os.path.join(project_root, 'frontend', 'templates')
    static_dir = os.path.join(project_root, 'frontend', 'static')

    app = Flask(
        __name__,
        template_folder=template_dir if os.path.exists(template_dir) else os.path.join(base_dir, 'templates'),
        static_folder=static_dir if os.path.exists(static_dir) else os.path.join(base_dir, 'static'),
        static_url_path='/static'
    )
    app.config.from_object(config_class)

    db.init_app(app)
    CORS(app)

    with app.app_context():
        # Auto-create database tables on startup if fresh
        instance_dir = os.path.join(project_root, 'instance')
        os.makedirs(instance_dir, exist_ok=True)
        db.create_all()
        try:
            from config import Config
            if not User.query.filter_by(email=Config.ADMIN_EMAIL).first():
                admin = User(
                    name=Config.ADMIN_NAME,
                    email=Config.ADMIN_EMAIL,
                    role='admin',
                    department='Examination Controller Office',
                    phone='9876543210',
                    is_active=True
                )
                admin.set_password(Config.ADMIN_PASSWORD)
                db.session.add(admin)
                db.session.commit()
        except Exception:
            pass

    @app.before_request
    def load_user():
        get_current_user()

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/api/auth/login', methods=['POST'])
    def login():
        data = request.get_json() or {}
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')

        if not email or not password:
            return jsonify({'error': 'Email and password are required.'}), 400

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            return jsonify({'error': 'Invalid email or password.'}), 401

        if not user.is_active:
            return jsonify({'error': 'Account is inactive. Please contact administration.'}), 403

        token = generate_auth_token(user)
        return jsonify({
            'message': 'Login successful.',
            'token': token,
            'user': user.to_dict()
        }), 200

    @app.route('/api/auth/register', methods=['POST'])
    def register():
        """Student self-registration only. Admin and Examiner cannot self-register."""
        data = request.get_json() or {}
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        name = data.get('name', '').strip()
        phone = data.get('phone', '').strip()
        department = data.get('department', '').strip()

        if not email or not password or not name or not department:
            return jsonify({'error': 'Name, email, password, and department are required.'}), 400
            return jsonify({'error': 'Name, email, and password are required.'}), 400

        if User.query.filter_by(email=email).first():
            return jsonify({'error': 'An account with this email already exists.'}), 409

        student = User(
            name=name,
            email=email,
            role='student',
            phone=phone,
            department=department,
            is_active=True
        )
        student.set_password(password)
        db.session.add(student)
        db.session.commit()

        token = generate_auth_token(student)
        return jsonify({
            'message': 'Registration successful.',
            'token': token,
            'user': student.to_dict()
        }), 201

    @app.route('/api/auth/me', methods=['GET'])
    @login_required
    def get_me():
        user = g.current_user
        return jsonify({'user': user.to_dict()}), 200

    @app.route('/api/auth/logout', methods=['POST'])
    def logout():
        return jsonify({'message': 'Logged out successfully.'}), 200

    return app

app = create_app()

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
