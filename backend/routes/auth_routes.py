from flask import Blueprint, request, jsonify, g
from models import db, User, ExaminerProfile
from auth import generate_auth_token, login_required

auth_bp = Blueprint('auth_bp', __name__)

@auth_bp.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    email = data.get('email', '').strip().lower()
    name = data.get('name', '').strip()
    password = data.get('password', '').strip()

    if not email or not name or not password:
        return jsonify({'error': 'Name, email, and password are required.'}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'An account with this email already exists.'}), 409

    student = User(
        name=name,
        email=email,
        role='student',
        phone=data.get('phone', '').strip(),
        department=data.get('department', '').strip(),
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

@auth_bp.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    email = data.get('email', '').strip().lower()
    password = data.get('password', '').strip()

    if not email or not password:
        return jsonify({'error': 'Email and password are required.'}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid email or password.'}), 401

    if not user.is_active:
        return jsonify({'error': 'Your account is currently inactive. Contact system administrator.'}), 403

    token = generate_auth_token(user)
    return jsonify({
        'message': 'Login successful.',
        'token': token,
        'user': user.to_dict()
    }), 200

@auth_bp.route('/api/auth/me', methods=['GET'])
@login_required
def get_current_user_profile():
    return jsonify({'user': g.current_user.to_dict()}), 200
