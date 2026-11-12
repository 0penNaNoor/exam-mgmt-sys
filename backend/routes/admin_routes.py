from flask import Blueprint, request, jsonify, g
from datetime import datetime
from models import db, User, ExaminerProfile, Course, Examination, ExaminationRubric, ExaminationSlot, Booking, Evaluation
from auth import roles_required
from cache import cache
from email_service import send_examiner_credentials_email

admin_bp = Blueprint('admin_bp', __name__)

@admin_bp.route('/api/admin/stats', methods=['GET'])
@roles_required('admin')
def get_admin_stats():
    return jsonify({
        'courses_count': Course.query.count(),
        'examinations_count': Examination.query.count(),
        'students_count': User.query.filter_by(role='student').count(),
        'examiners_count': User.query.filter_by(role='examiner').count(),
        'bookings_count': Booking.query.count(),
        'slots_count': ExaminationSlot.query.count()
    }), 200

@admin_bp.route('/api/admin/courses', methods=['GET'])
@roles_required('admin')
def get_courses():
    courses = Course.query.order_by(Course.course_code).all()
    return jsonify({'courses': [c.to_dict() for c in courses]}), 200

@admin_bp.route('/api/admin/courses', methods=['POST'])
@roles_required('admin')
def create_course():
    data = request.get_json() or {}
    course_code = data.get('course_code', '').strip().upper()
    name = data.get('name', '').strip()
    if not course_code or not name:
        return jsonify({'error': 'Course code and name are required.'}), 400

    if Course.query.filter_by(course_code=course_code).first():
        return jsonify({'error': f'Course with code {course_code} already exists.'}), 409

    course = Course(
        course_code=course_code,
        name=name,
        description=data.get('description', '').strip(),
        status=data.get('status', 'active')
    )
    db.session.add(course)
    db.session.commit()
    return jsonify({'message': 'Course created successfully.', 'course': course.to_dict()}), 201
