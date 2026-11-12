def depts_match(d1, d2):
    if not d1 or not d2:
        return False
    a = d1.strip().upper()
    b = d2.strip().upper()
    if a == b or a in b or b in a:
        return True
    aliases = {
        'CSE': ['COMPUTER', 'CS', 'CSE'],
        'EEE': ['ELECTRICAL', 'EEE'],
        'ECE': ['ELECTRONICS', 'ECE'],
        'CIVIL': ['CIVIL'],
        'MECH': ['MECHANICAL', 'MECH'],
        'IT': ['INFORMATION TECHNOLOGY', 'IT']
    }
    for key, alist in aliases.items():
        mA = (a == key or any(x in a for x in alist))
        mB = (b == key or any(x in b for x in alist))
        if mA and mB:
            return True
    return False

import os
import uuid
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
from email_service import send_examiner_credentials
import cache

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

    @app.route('/api/admin/stats', methods=['GET'])
    @roles_required('admin')
    def admin_stats():
        active_examiners = User.query.filter_by(role='examiner', is_active=True).count()
        total_examiners = User.query.filter_by(role='examiner').count()
        stats = {
            'courses_count': Course.query.count(),
            'examinations_count': Examination.query.count(),
            'students_count': User.query.filter_by(role='student').count(),
            'examiners_count': active_examiners,
            'active_examiners_count': active_examiners,
            'total_examiners_count': total_examiners,
            'slots_count': ExaminationSlot.query.count(),
            'bookings_count': Booking.query.count(),
            'completed_bookings_count': Booking.query.filter_by(status='Completed').count(),
            'evaluations_count': Evaluation.query.count()
        }
        return jsonify(stats), 200

    @app.route('/api/courses', methods=['GET'])
    @login_required
    def get_courses():
        courses = Course.query.order_by(Course.course_code).all()
        return jsonify({'courses': [c.to_dict() for c in courses]}), 200

    @app.route('/api/courses', methods=['POST'])
    @roles_required('admin')
    def create_course():
        data = request.get_json() or {}
        code = data.get('course_code', '').strip().upper()
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        department = data.get('department', '').strip()
        status = data.get('status', 'active')

        if not code or not name:
            return jsonify({'error': 'Course code and name are required.'}), 400

        if Course.query.filter_by(course_code=code).first():
            return jsonify({'error': 'A course with this code already exists.'}), 409

        course = Course(
            course_code=code,
            name=name,
            description=description,
            department=department,
            status=status
        )
        db.session.add(course)
        db.session.commit()
        cache.invalidate_exam_cache()
        return jsonify({'message': 'Course created successfully.', 'course': course.to_dict()}), 201

    @app.route('/api/courses/<int:course_id>', methods=['PUT'])
    @roles_required('admin')
    def update_course(course_id):
        course = Course.query.get_or_404(course_id)
        data = request.get_json() or {}
        code = data.get('course_code', '').strip().upper()
        name = data.get('name', '').strip()

        if code and code != course.course_code:
            if Course.query.filter_by(course_code=code).first():
                return jsonify({'error': 'Another course already uses this code.'}), 409
            course.course_code = code

        if name:
            course.name = name
        if 'description' in data:
            course.description = data.get('description', '')
        if 'department' in data:
            course.department = data.get('department', '').strip()
        if 'status' in data:
            course.status = data.get('status', 'active')

        db.session.commit()
        cache.invalidate_exam_cache()
        return jsonify({'message': 'Course updated successfully.', 'course': course.to_dict()}), 200

    @app.route('/api/courses/<int:course_id>', methods=['DELETE'])
    @roles_required('admin')
    def delete_course(course_id):
        course = Course.query.get_or_404(course_id)
        db.session.delete(course)
        db.session.commit()
        cache.invalidate_exam_cache()
        return jsonify({'message': 'Course deleted successfully.'}), 200

    @app.route('/api/examiners', methods=['GET'])
    @roles_required('admin')
    def get_examiners():
        examiners = User.query.filter_by(role='examiner').order_by(User.name).all()
        return jsonify({'examiners': [e.to_dict() for e in examiners]}), 200

    @app.route('/api/examiners', methods=['POST'])
    @roles_required('admin')
    def create_examiner():
        data = request.get_json() or {}
        email = data.get('email', '').strip().lower()
        name = data.get('name', '').strip()
        password = data.get('password', '').strip()
        if not password:
            return jsonify({'error': 'Password is required for examiner.'}), 400
        department = data.get('department', '').strip()
        phone = data.get('phone', '').strip()
        qualifications = data.get('qualifications', '').strip()
        contact_details = data.get('contact_details', '').strip() or phone

        if not email or not name:
            return jsonify({'error': 'Examiner email and name are required.'}), 400

        if User.query.filter_by(email=email).first():
            return jsonify({'error': 'A user with this email already exists.'}), 409

        examiner = User(
            name=name,
            email=email,
            role='examiner',
            department=department,
            phone=phone,
            is_active=True
        )
        examiner.set_password(password)
        db.session.add(examiner)
        db.session.flush()

        profile = ExaminerProfile(
            user_id=examiner.id,
            department=department,
            qualifications=qualifications,
            contact_details=contact_details
        )
        db.session.add(profile)
        db.session.commit()

        cache.invalidate_exam_cache()
        send_examiner_credentials(name, email, password)

        return jsonify({'message': 'Examiner created and credentials sent.', 'examiner': examiner.to_dict()}), 201

    @app.route('/api/examiners/<int:examiner_id>', methods=['PUT'])
    @roles_required('admin')
    def update_examiner(examiner_id):
        examiner = User.query.get_or_404(examiner_id)
        if examiner.role != 'examiner':
            return jsonify({'error': 'User is not an examiner.'}), 400

        data = request.get_json() or {}
        if 'name' in data and data['name'].strip():
            examiner.name = data['name'].strip()
        if 'phone' in data:
            examiner.phone = data['phone'].strip()
        if 'department' in data:
            examiner.department = data['department'].strip()
        if 'is_active' in data:
            examiner.is_active = bool(data['is_active'])

        if not examiner.examiner_profile:
            examiner.examiner_profile = ExaminerProfile(user_id=examiner.id)

        if 'qualifications' in data:
            examiner.examiner_profile.qualifications = data['qualifications']
        if 'contact_details' in data:
            examiner.examiner_profile.contact_details = data['contact_details']

        db.session.commit()
        cache.invalidate_exam_cache()
        return jsonify({'message': 'Examiner updated successfully.', 'examiner': examiner.to_dict()}), 200

    @app.route('/api/examiners/<int:examiner_id>/status', methods=['POST'])
    @app.route('/api/examiners/<int:examiner_id>/toggle-status', methods=['POST'])
    @roles_required('admin')
    def toggle_examiner_status(examiner_id):
        examiner = User.query.get_or_404(examiner_id)
        if examiner.role != 'examiner':
            return jsonify({'error': 'User is not an examiner.'}), 400

        examiner.is_active = not examiner.is_active
        db.session.commit()
        cache.invalidate_exam_cache()
        return jsonify({
            'message': f"Examiner {'activated' if examiner.is_active else 'deactivated'} successfully.",
            'examiner': examiner.to_dict()
        }), 200

    @app.route('/api/examiners/<int:examiner_id>', methods=['DELETE'])
    @roles_required('admin')
    def delete_examiner(examiner_id):
        examiner = User.query.get_or_404(examiner_id)
        if examiner.role != 'examiner':
            return jsonify({'error': 'User is not an examiner.'}), 400

        examiner.is_active = False
        db.session.commit()
        cache.invalidate_exam_cache()
        return jsonify({'message': 'Examiner deactivated successfully.', 'examiner': examiner.to_dict()}), 200

    @app.route('/api/examinations', methods=['GET'])
    @login_required
    def get_examinations():
        cache_key = "cache:examinations:all"
        cached = cache.get_cache(cache_key)
        if cached:
            return jsonify({'examinations': cached, 'from_cache': True}), 200

        exams = Examination.query.order_by(Examination.created_at.desc()).all()
        result = [e.to_dict(include_details=True) for e in exams]
        cache.set_cache(cache_key, result, timeout=120)
        return jsonify({'examinations': result, 'from_cache': False}), 200

    @app.route('/api/examinations/<int:exam_id>', methods=['GET'])
    @login_required
    def get_examination(exam_id):
        cache_key = f"cache:examinations:{exam_id}"
        cached = cache.get_cache(cache_key)
        if cached:
            return jsonify({'examination': cached, 'from_cache': True}), 200

        exam = Examination.query.get_or_404(exam_id)
        result = exam.to_dict(include_details=True)
        cache.set_cache(cache_key, result, timeout=120)
        return jsonify({'examination': result, 'from_cache': False}), 200

    @app.route('/api/examinations', methods=['POST'])
    @roles_required('admin')
    def create_examination():
        data = request.get_json() or {}
        course_id = data.get('course_id')
        name = data.get('name', '').strip()
        exam_type = data.get('exam_type', 'Viva')
        duration = int(data.get('duration', 30))
        max_marks = float(data.get('max_marks', 100.0))
        status = data.get('status', 'Draft')
        instructions = data.get('instructions', '').strip()

        if not course_id or not name:
            return jsonify({'error': 'Course and Examination name are required.'}), 400

        def parse_date(date_str):
            if not date_str:
                return None
            return datetime.strptime(date_str, '%Y-%m-%d').date()

        exam = Examination(
            course_id=course_id,
            name=name,
            exam_type=exam_type,
            duration=duration,
            max_marks=max_marks,
            status=status,
            instructions=instructions,
            slot_creation_start=parse_date(data.get('slot_creation_start')),
            slot_creation_end=parse_date(data.get('slot_creation_end')),
            booking_start=parse_date(data.get('booking_start')),
            booking_end=parse_date(data.get('booking_end'))
        )

        examiner_ids = data.get('examiner_ids', [])
        if examiner_ids:
            assigned = User.query.filter(User.id.in_(examiner_ids), User.role == 'examiner').all()
            # Enforce same-department faculty assignment
            if exam.course and exam.course.department:
                c_dept = exam.course.department.strip().lower()
                assigned = [ex for ex in assigned if ex.department and (ex.department.strip().lower() == c_dept or ex.department.strip().lower() in c_dept or c_dept in ex.department.strip().lower())]
            exam.assigned_examiners = assigned

        db.session.add(exam)
        db.session.commit()
        cache.invalidate_exam_cache()

        return jsonify({'message': 'Examination created successfully.', 'examination': exam.to_dict(include_details=True)}), 201

    @app.route('/api/examinations/<int:exam_id>', methods=['PUT'])
    @roles_required('admin')
    def update_examination(exam_id):
        exam = Examination.query.get_or_404(exam_id)
        data = request.get_json() or {}

        def parse_date(date_str):
            if not date_str:
                return None
            return datetime.strptime(date_str, '%Y-%m-%d').date()

        if 'name' in data and data['name'].strip():
            exam.name = data['name'].strip()
        if 'course_id' in data:
            exam.course_id = data['course_id']
        if 'exam_type' in data:
            exam.exam_type = data['exam_type']
        if 'duration' in data:
            exam.duration = int(data['duration'])
        if 'max_marks' in data:
            exam.max_marks = float(data['max_marks'])
        if 'status' in data:
            exam.status = data['status']
        if 'instructions' in data:
            exam.instructions = data['instructions']
        if 'slot_creation_start' in data:
            exam.slot_creation_start = parse_date(data['slot_creation_start'])
        if 'slot_creation_end' in data:
            exam.slot_creation_end = parse_date(data['slot_creation_end'])
        if 'booking_start' in data:
            exam.booking_start = parse_date(data['booking_start'])
        if 'booking_end' in data:
            exam.booking_end = parse_date(data['booking_end'])

        if 'examiner_ids' in data:
            examiner_ids = data['examiner_ids']
            assigned = User.query.filter(User.id.in_(examiner_ids), User.role == 'examiner').all()
            # Enforce same-department faculty assignment
            if exam.course and exam.course.department:
                c_dept = exam.course.department.strip().lower()
                assigned = [ex for ex in assigned if ex.department and (ex.department.strip().lower() == c_dept or ex.department.strip().lower() in c_dept or c_dept in ex.department.strip().lower())]
            exam.assigned_examiners = assigned

        db.session.commit()
        cache.invalidate_exam_cache(exam.id)
        return jsonify({'message': 'Examination updated successfully.', 'examination': exam.to_dict(include_details=True)}), 200

    @app.route('/api/examinations/<int:exam_id>', methods=['DELETE'])
    @roles_required('admin')
    def delete_examination(exam_id):
        exam = Examination.query.get_or_404(exam_id)
        db.session.delete(exam)
        db.session.commit()
        cache.invalidate_exam_cache(exam_id)
        return jsonify({'message': 'Examination deleted successfully.'}), 200

    @app.route('/api/examinations/<int:exam_id>/status', methods=['POST'])
    @roles_required('admin')
    def update_examination_status(exam_id):
        exam = Examination.query.get_or_404(exam_id)
        data = request.get_json() or {}
        new_status = data.get('status')
        valid_statuses = ['Draft', 'Slot Creation', 'Booking Open', 'Closed', 'Completed']
        if new_status not in valid_statuses:
            return jsonify({'error': f'Invalid status. Must be one of {valid_statuses}'}), 400

        exam.status = new_status
        db.session.commit()
        cache.invalidate_exam_cache(exam.id)
        return jsonify({'message': f'Examination status updated to {new_status}.', 'examination': exam.to_dict()}), 200

    @app.route('/api/examinations/<int:exam_id>/publish-results', methods=['POST'])
    @roles_required('admin')
    def publish_results(exam_id):
        exam = Examination.query.get_or_404(exam_id)
        data = request.get_json() or {}
        publish = data.get('publish', True)
        exam.results_published = publish
        db.session.commit()
        cache.invalidate_exam_cache(exam.id)
        return jsonify({
            'message': f"Results {'published' if publish else 'unpublished'} successfully.",
            'examination': exam.to_dict()
        }), 200

    @app.route('/api/examinations/<int:exam_id>/rubrics', methods=['GET'])
    @login_required
    def get_rubrics(exam_id):
        cache_key = f"cache:rubrics:{exam_id}"
        cached = cache.get_cache(cache_key)
        if cached:
            return jsonify({'rubrics': cached, 'from_cache': True}), 200

        rubrics = ExaminationRubric.query.filter_by(examination_id=exam_id).all()
        result = [r.to_dict() for r in rubrics]
        cache.set_cache(cache_key, result, timeout=300)
        return jsonify({'rubrics': result, 'from_cache': False}), 200

    @app.route('/api/examinations/<int:exam_id>/rubrics', methods=['POST'])
    @roles_required('admin')
    def add_rubric(exam_id):
        exam = Examination.query.get_or_404(exam_id)
        data = request.get_json() or {}
        criterion_name = data.get('criterion_name', '').strip()
        max_marks = float(data.get('max_marks', 0))
        weightage = float(data.get('weightage', 1.0))
        description = data.get('description', '').strip()

        if not criterion_name or max_marks <= 0:
            return jsonify({'error': 'Criterion name and positive max marks are required.'}), 400

        rubric = ExaminationRubric(
            examination_id=exam.id,
            criterion_name=criterion_name,
            max_marks=max_marks,
            weightage=weightage,
            description=description
        )
        db.session.add(rubric)
        db.session.commit()
        cache.invalidate_rubric_cache(exam.id)

        return jsonify({'message': 'Rubric criterion added successfully.', 'rubric': rubric.to_dict()}), 201

    @app.route('/api/rubrics/<int:rubric_id>', methods=['PUT'])
    @roles_required('admin')
    def update_rubric(rubric_id):
        rubric = ExaminationRubric.query.get_or_404(rubric_id)
        data = request.get_json() or {}

        if 'criterion_name' in data and data['criterion_name'].strip():
            rubric.criterion_name = data['criterion_name'].strip()
        if 'max_marks' in data:
            rubric.max_marks = float(data['max_marks'])
        if 'weightage' in data:
            rubric.weightage = float(data['weightage'])
        if 'description' in data:
            rubric.description = data['description']

        db.session.commit()
        cache.invalidate_rubric_cache(rubric.examination_id)
        return jsonify({'message': 'Rubric updated successfully.', 'rubric': rubric.to_dict()}), 200

    @app.route('/api/rubrics/<int:rubric_id>', methods=['DELETE'])
    @roles_required('admin')
    def delete_rubric(rubric_id):
        rubric = ExaminationRubric.query.get_or_404(rubric_id)
        exam_id = rubric.examination_id
        db.session.delete(rubric)
        db.session.commit()
        cache.invalidate_rubric_cache(exam_id)
        return jsonify({'message': 'Rubric criterion deleted.'}), 200

    @app.route('/api/admin/slots', methods=['GET'])
    @roles_required('admin')
    def admin_slots():
        exam_id = request.args.get('exam_id', type=int)
        query = ExaminationSlot.query
        if exam_id:
            query = query.filter_by(examination_id=exam_id)
        slots = query.order_by(ExaminationSlot.date.desc(), ExaminationSlot.start_time).all()
        return jsonify({'slots': [s.to_dict() for s in slots]}), 200

    
    @app.route('/api/admin/slots/<int:slot_id>/reschedule', methods=['POST', 'PUT'])
    @roles_required('admin')
    def admin_reschedule_slot(slot_id):
        slot = ExaminationSlot.query.get_or_404(slot_id)
        if (slot.examination and slot.examination.status == 'Completed') or slot.status == 'Completed':
            return jsonify({'error': 'Cannot reschedule a completed examination slot.'}), 400
        data = request.get_json() or {}
        new_date_str = data.get('date', '').strip()
        new_start_time = data.get('start_time', '').strip()
        new_end_time = data.get('end_time', '').strip()

        if new_date_str:
            try:
                slot.date = datetime.strptime(new_date_str, '%Y-%m-%d').date()
            except ValueError:
                return jsonify({'error': 'Invalid date format. Expected YYYY-MM-DD.'}), 400
        if new_start_time:
            slot.start_time = new_start_time
        if new_end_time:
            slot.end_time = new_end_time

        db.session.commit()
        cache.invalidate_schedule_cache(slot.examination_id)
        return jsonify({'message': 'Slot date and time rescheduled successfully.', 'slot': slot.to_dict()}), 200

    @app.route('/api/admin/bookings', methods=['GET'])
    @roles_required('admin')
    def admin_bookings():
        exam_id = request.args.get('exam_id', type=int)
        student_id = request.args.get('student_id', type=int)
        query = Booking.query.join(ExaminationSlot)
        if exam_id:
            query = query.filter(ExaminationSlot.examination_id == exam_id)
        if student_id:
            query = query.filter(Booking.student_id == student_id)
        bookings = query.order_by(Booking.booking_date.desc()).all()
        return jsonify({'bookings': [b.to_dict() for b in bookings]}), 200

    @app.route('/api/admin/bookings/<int:booking_id>/reschedule', methods=['POST'])
    @roles_required('admin')
    def reschedule_booking(booking_id):
        booking = Booking.query.get_or_404(booking_id)

        # Check if booking or examination is completed
        if (booking.slot and booking.slot.examination and booking.slot.examination.status == 'Completed') or booking.status == 'Completed':
            return jsonify({'error': 'Cannot reschedule a completed booking or examination.'}), 400
        data = request.get_json() or {}
        new_slot_id = data.get('new_slot_id')

        if not new_slot_id:
            return jsonify({'error': 'New slot ID is required.'}), 400

        new_slot = ExaminationSlot.query.get_or_404(new_slot_id)
        if new_slot.examination_id != booking.slot.examination_id:
            return jsonify({'error': 'New slot must belong to the same examination.'}), 400

        # Enforce faculty belongs to same department
        course_dept = booking.slot.examination.course.department if (booking.slot and booking.slot.examination and booking.slot.examination.course) else None
        if course_dept and new_slot.examiner and new_slot.examiner.department:
            if not depts_match(course_dept, new_slot.examiner.department):
                return jsonify({'error': f'Cannot reschedule to a slot with faculty from {new_slot.examiner.department}. This exam belongs to {course_dept}.'}), 400

        if new_slot.available_seats <= 0:
            return jsonify({'error': 'Selected new slot has no available capacity.'}), 400

        old_slot = booking.slot
        old_slot.available_seats += 1
        old_slot.update_status()

        new_slot.available_seats -= 1
        new_slot.update_status()

        booking.slot_id = new_slot.id
        booking.rescheduled_by_admin = True
        booking.status = 'Booked'

        db.session.commit()
        cache.invalidate_schedule_cache(booking.slot.examination_id)

        return jsonify({'message': 'Booking rescheduled successfully.', 'booking': booking.to_dict()}), 200

    @app.route('/api/admin/slots/<int:slot_id>/reassign-examiner', methods=['POST'])
    @roles_required('admin')
    def reassign_examiner(slot_id):
        slot = ExaminationSlot.query.get_or_404(slot_id)
        data = request.get_json() or {}
        new_examiner_id = data.get('new_examiner_id')

        # Check if examination is already completed
        if (slot.examination and slot.examination.status == 'Completed') or slot.status == 'Completed':
            return jsonify({'error': 'Cannot reassign examiner for a completed examination.'}), 400

        new_examiner = User.query.filter_by(id=new_examiner_id, role='examiner', is_active=True).first()
        if not new_examiner:
            return jsonify({'error': 'Active examiner not found.'}), 404

        # Enforce same-department faculty reassign
        course_dept = slot.examination.course.department if (slot.examination and slot.examination.course) else None
        if not course_dept and slot.examiner and slot.examiner.department:
            course_dept = slot.examiner.department
        if course_dept and new_examiner.department:
            if not depts_match(course_dept, new_examiner.department):
                return jsonify({'error': f'Examiner {new_examiner.name} ({new_examiner.department}) cannot be assigned to {course_dept} examination.'}), 400

        slot.examiner_id = new_examiner.id
        if slot.examination and new_examiner not in slot.examination.assigned_examiners:
            slot.examination.assigned_examiners.append(new_examiner)

        db.session.commit()
        cache.invalidate_schedule_cache(slot.examination_id)
        cache.invalidate_exam_cache()

        return jsonify({'message': f'Examiner reassigned to {new_examiner.name}.', 'slot': slot.to_dict()}), 200

    @app.route('/api/admin/students', methods=['GET'])
    @roles_required('admin')
    def admin_students():
        students = User.query.filter_by(role='student').order_by(User.name).all()
        return jsonify({'students': [s.to_dict() for s in students]}), 200

    @app.route('/api/admin/history', methods=['GET'])
    @roles_required('admin')
    def admin_history():
        """Comprehensive historical view of all examinations, bookings, evaluations."""
        bookings = Booking.query.order_by(Booking.booking_date.desc()).all()
        return jsonify({'history': [b.to_dict() for b in bookings]}), 200

    @app.route('/api/examiner/dashboard', methods=['GET'])
    @roles_required('examiner')
    def examiner_dashboard():
        user = g.current_user

        assigned_exams = user.assigned_examinations

        slots = ExaminationSlot.query.filter_by(examiner_id=user.id).all()

        slot_ids = [s.id for s in slots]
        bookings = Booking.query.filter(Booking.slot_id.in_(slot_ids)).all() if slot_ids else []
        booked_students_count = len([b for b in bookings if b.status == 'Booked'])

        pending_evaluations = len([b for b in bookings if b.status == 'Booked' and not b.evaluation])

        return jsonify({
            'assigned_exams_count': len(assigned_exams),
            'slots_count': len(slots),
            'booked_students_count': booked_students_count,
            'pending_evaluations_count': pending_evaluations
        }), 200

    @app.route('/api/examiner/assigned-exams', methods=['GET'])
    @roles_required('examiner')
    def examiner_assigned_exams():
        user = g.current_user
        exams = user.assigned_examinations
        return jsonify({'examinations': [e.to_dict(include_details=True) for e in exams]}), 200

    @app.route('/api/examiner/slots', methods=['GET'])
    @roles_required('examiner')
    def examiner_slots():
        user = g.current_user
        slots = ExaminationSlot.query.filter_by(examiner_id=user.id).order_by(ExaminationSlot.date.desc()).all()
        return jsonify({'slots': [s.to_dict() for s in slots]}), 200

    @app.route('/api/examiner/slots', methods=['POST'])
    @roles_required('examiner')
    def create_slot():
        user = g.current_user
        data = request.get_json() or {}
        examination_id = data.get('examination_id')
        date_str = data.get('date', '').strip()
        start_time = data.get('start_time', '').strip()
        end_time = data.get('end_time', '').strip()
        capacity = int(data.get('capacity', 1))
        meeting_link = data.get('meeting_link', '').strip()

        if not examination_id or not date_str or not start_time or not end_time:
            return jsonify({'error': 'Examination, Date, Start time, and End time are required.'}), 400

        exam = Examination.query.get_or_404(examination_id)

        if not exam.is_slot_creation_open():
            return jsonify({
                'error': f'Slot creation is closed for {exam.name}. Allowed creation window: {exam.slot_creation_start} to {exam.slot_creation_end}.'
            }), 400

        try:
            slot_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD.'}), 400

        slot = ExaminationSlot(
            examination_id=exam.id,
            examiner_id=user.id,
            date=slot_date,
            start_time=start_time,
            end_time=end_time,
            capacity=capacity,
            available_seats=capacity,
            status='Available',
            meeting_link=meeting_link
        )
        db.session.add(slot)
        db.session.commit()
        cache.invalidate_schedule_cache(exam.id)

        return jsonify({'message': 'Slot created successfully.', 'slot': slot.to_dict()}), 201

    @app.route('/api/examiner/slots/<int:slot_id>', methods=['PUT'])
    @roles_required('examiner')
    def update_slot(slot_id):
        user = g.current_user
        slot = ExaminationSlot.query.get_or_404(slot_id)

        if slot.examiner_id != user.id:
            return jsonify({'error': 'Unauthorized to edit this slot.'}), 403

        active_bookings = Booking.query.filter_by(slot_id=slot.id, status='Booked').count()
        if active_bookings > 0:
            return jsonify({'error': 'Cannot edit slot because students have already booked it.'}), 400

        data = request.get_json() or {}
        if 'date' in data and data['date']:
            slot.date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        if 'start_time' in data:
            slot.start_time = data['start_time']
        if 'end_time' in data:
            slot.end_time = data['end_time']
        if 'capacity' in data:
            slot.capacity = int(data['capacity'])
            slot.available_seats = slot.capacity - active_bookings
            slot.update_status()
        if 'meeting_link' in data:
            slot.meeting_link = data['meeting_link']

        db.session.commit()
        cache.invalidate_schedule_cache(slot.examination_id)
        return jsonify({'message': 'Slot updated successfully.', 'slot': slot.to_dict()}), 200

    @app.route('/api/examiner/slots/<int:slot_id>', methods=['DELETE'])
    @roles_required('examiner')
    def delete_slot(slot_id):
        user = g.current_user
        slot = ExaminationSlot.query.get_or_404(slot_id)

        if slot.examiner_id != user.id:
            return jsonify({'error': 'Unauthorized to delete this slot.'}), 403

        active_bookings = Booking.query.filter_by(slot_id=slot.id, status='Booked').count()
        if active_bookings > 0:
            return jsonify({'error': 'Cannot delete slot with active student bookings.'}), 400

        exam_id = slot.examination_id
        db.session.delete(slot)
        db.session.commit()
        cache.invalidate_schedule_cache(exam_id)
        return jsonify({'message': 'Slot removed successfully.'}), 200

    @app.route('/api/examiner/bookings', methods=['GET'])
    @roles_required('examiner')
    def examiner_bookings():
        user = g.current_user

        bookings = (
            Booking.query
            .join(ExaminationSlot)
            .filter(
                ExaminationSlot.examiner_id == user.id,
                Booking.status != 'Cancelled'
            )
            .order_by(ExaminationSlot.date.asc(), ExaminationSlot.start_time.asc())
            .all()
        )
        return jsonify({'bookings': [b.to_dict() for b in bookings]}), 200

    @app.route('/api/examiner/evaluation/<int:booking_id>', methods=['GET'])
    @roles_required('examiner')
    def get_evaluation(booking_id):
        user = g.current_user
        booking = Booking.query.get_or_404(booking_id)

        if booking.slot.examiner_id != user.id:
            return jsonify({'error': 'Unauthorized: This student is not booked into your slot.'}), 403

        rubrics = ExaminationRubric.query.filter_by(examination_id=booking.slot.examination_id).all()
        eval_data = booking.evaluation.to_dict() if booking.evaluation else None

        return jsonify({
            'booking': booking.to_dict(),
            'rubrics': [r.to_dict() for r in rubrics],
            'evaluation': eval_data
        }), 200

    @app.route('/api/examiner/evaluation/<int:booking_id>', methods=['POST'])
    @roles_required('examiner')
    def submit_evaluation(booking_id):
        user = g.current_user
        booking = Booking.query.get_or_404(booking_id)

        if booking.slot.examiner_id != user.id:
            return jsonify({'error': 'Unauthorized: This student is not booked into your slot.'}), 403

        data = request.get_json() or {}
        remarks = data.get('remarks', '').strip()
        rubric_scores_data = data.get('rubric_scores', [])

        total_marks = 0.0
        rubric_items = []

        if rubric_scores_data:
            for item in rubric_scores_data:
                rubric = ExaminationRubric.query.get(item.get('rubric_id'))
                if rubric:
                    awarded = float(item.get('marks_awarded', 0))

                    awarded = max(0.0, min(awarded, rubric.max_marks))
                    total_marks += awarded
                    rubric_items.append({'rubric_id': rubric.id, 'marks': awarded})
        else:
            total_marks = float(data.get('total_marks', 0))

        evaluation = booking.evaluation
        if not evaluation:
            evaluation = Evaluation(
                booking_id=booking.id,
                student_id=booking.student_id,
                examiner_id=user.id,
                total_marks=total_marks,
                remarks=remarks,
                status='Completed'
            )
            db.session.add(evaluation)
            db.session.flush()
        else:
            evaluation.total_marks = total_marks
            evaluation.remarks = remarks
            evaluation.evaluation_date = datetime.utcnow()
            evaluation.status = 'Completed'

            RubricScore.query.filter_by(evaluation_id=evaluation.id).delete()

        for item in rubric_items:
            score = RubricScore(
                evaluation_id=evaluation.id,
                rubric_id=item['rubric_id'],
                marks_awarded=item['marks']
            )
            db.session.add(score)

        booking.status = 'Completed'
        db.session.commit()

        return jsonify({'message': 'Evaluation submitted successfully.', 'evaluation': evaluation.to_dict()}), 200

    @app.route('/api/student/dashboard', methods=['GET'])
    @roles_required('student')
    def student_dashboard():
        user = g.current_user
        bookings = Booking.query.filter_by(student_id=user.id).all()
        upcoming = [b for b in bookings if b.status == 'Booked']
        published_results = [b for b in bookings if b.evaluation and b.slot.examination.results_published]

        available_exams = Examination.query.filter_by(status='Booking Open').all()

        return jsonify({
            'upcoming_exams_count': len(upcoming),
            'completed_exams_count': len([b for b in bookings if b.status == 'Completed']),
            'published_results_count': len(published_results),
            'available_exams_count': len(available_exams)
        }), 200

    @app.route('/api/student/examinations', methods=['GET'])
    @login_required
    def student_examinations():
        """List and search available examinations for students with department eligibility flags."""
        user = g.current_user
        search = request.args.get('q', '').strip().lower()
        course_id = request.args.get('course_id', type=int)

        user_dept = (user.department or '').strip() if user else ''
        cache_key = f"cache:examinations:student_view:{user.id if user else 'guest'}:{user_dept}"
        if not search and not course_id:
            cached = cache.get_cache(cache_key)
            if cached:
                return jsonify({'examinations': cached, 'from_cache': True}), 200

        query = Examination.query.filter(Examination.status.in_(['Booking Open', 'Slot Creation']))
        if course_id:
            query = query.filter_by(course_id=course_id)
        if search:
            query = query.join(Course).filter(
                (Examination.name.ilike(f'%{search}%')) |
                (Course.name.ilike(f'%{search}%')) |
                (Course.course_code.ilike(f'%{search}%'))
            )

        exams = query.order_by(Examination.created_at.desc()).all()
        result = []
        for e in exams:
            item = e.to_dict(include_details=True)
            course_dept = e.course.department.strip() if (e.course and e.course.department) else None
            is_eligible = True
            eligibility_reason = ""
            if user and user.role == 'student' and user.department and course_dept:
                if not depts_match(user.department, course_dept):
                    is_eligible = False
                    eligibility_reason = f"Restricted to {course_dept} department students. Your department is {user.department}."
            item['is_eligible'] = is_eligible
            item['eligibility_reason'] = eligibility_reason
            item['course_department'] = course_dept or ''
            result.append(item)

        if not search and not course_id:
            cache.set_cache(cache_key, result, timeout=60)

        return jsonify({'examinations': result, 'from_cache': False}), 200

    @app.route('/api/student/examinations/<int:exam_id>/slots', methods=['GET'])
    @login_required
    def get_examination_slots(exam_id):
        cache_key = f"cache:schedules:{exam_id}"
        cached = cache.get_cache(cache_key)
        if cached:
            return jsonify({'slots': cached, 'from_cache': True}), 200

        slots = (
            ExaminationSlot.query
            .filter_by(examination_id=exam_id)
            .order_by(ExaminationSlot.date.asc(), ExaminationSlot.start_time.asc())
            .all()
        )
        result = [s.to_dict() for s in slots]
        cache.set_cache(cache_key, result, timeout=60)
        return jsonify({'slots': result, 'from_cache': False}), 200

    @app.route('/api/student/book-slot', methods=['POST'])
    @roles_required('student')
    def book_slot():
        user = g.current_user
        data = request.get_json() or {}
        slot_id = data.get('slot_id')

        if not slot_id:
            return jsonify({'error': 'Slot ID is required.'}), 400

        slot = ExaminationSlot.query.get_or_404(slot_id)
        exam = slot.examination

        if not exam.is_booking_open():
            return jsonify({
                'error': f'Booking is not open for this examination. Window: {exam.booking_start} to {exam.booking_end}.'
            }), 400

        # Enforce student branch/department eligibility
        course_dept = exam.course.department.strip() if (exam.course and exam.course.department) else None
        if user.department and course_dept:
            if not depts_match(user.department, course_dept):
                return jsonify({
                    'error': f'You are not eligible to book this examination. Course is restricted to {course_dept} students (Your registered department is {user.department}).'
                }), 403

        existing_booking = (
            Booking.query
            .join(ExaminationSlot)
            .filter(
                Booking.student_id == user.id,
                ExaminationSlot.examination_id == exam.id,
                Booking.status == 'Booked'
            )
            .first()
        )
        if existing_booking:
            return jsonify({
                'error': f'You have already booked a slot for {exam.name}. Duplicate bookings are not allowed.'
            }), 409

        if slot.available_seats <= 0:
            slot.status = 'Full'
            db.session.commit()
            return jsonify({'error': 'This examination slot is full.'}), 400

        slot.available_seats -= 1
        slot.update_status()

        booking = Booking(
            student_id=user.id,
            slot_id=slot.id,
            status='Booked'
        )
        db.session.add(booking)
        db.session.commit()
        cache.invalidate_schedule_cache(exam.id)

        return jsonify({'message': 'Slot booked successfully!', 'booking': booking.to_dict()}), 201

    @app.route('/api/student/cancel-booking/<int:booking_id>', methods=['POST'])
    @roles_required('student')
    def cancel_booking(booking_id):
        user = g.current_user
        booking = Booking.query.get_or_404(booking_id)

        if booking.student_id != user.id:
            return jsonify({'error': 'Unauthorized to cancel this booking.'}), 403

        if booking.status != 'Booked':
            return jsonify({'error': f'Cannot cancel booking with status {booking.status}.'}), 400

        slot = booking.slot
        exam = slot.examination

        today = date.today()
        if slot.date < today:
            return jsonify({'error': 'Cannot cancel a booking after the examination date.'}), 400

        if exam.booking_end and today > exam.booking_end:
            return jsonify({'error': 'Cannot cancel booking after the examination booking deadline.'}), 400

        slot.available_seats += 1
        slot.update_status()

        booking.status = 'Cancelled'
        db.session.commit()
        cache.invalidate_schedule_cache(exam.id)

        return jsonify({'message': 'Booking cancelled successfully.', 'booking': booking.to_dict()}), 200

    @app.route('/api/student/bookings', methods=['GET'])
    @roles_required('student')
    def student_bookings():
        user = g.current_user
        bookings = (
            Booking.query
            .filter_by(student_id=user.id)
            .order_by(Booking.booking_date.desc())
            .all()
        )
        return jsonify({'bookings': [b.to_dict() for b in bookings]}), 200

    @app.route('/api/student/results', methods=['GET'])
    @roles_required('student')
    def student_results():
        """View published examination results and feedback."""
        user = g.current_user
        bookings = (
            Booking.query
            .filter_by(student_id=user.id)
            .order_by(Booking.booking_date.desc())
            .all()
        )

        published = []
        for b in bookings:
            exam = b.slot.examination if b.slot else None
            if exam and exam.results_published and b.evaluation:
                published.append({
                    'booking_id': b.id,
                    'examination_id': exam.id,
                    'examination_name': exam.name,
                    'course_code': exam.course.course_code if exam.course else '',
                    'course_name': exam.course.name if exam.course else '',
                    'exam_date': b.slot.date.strftime('%Y-%m-%d') if b.slot and b.slot.date else '',
                    'examiner_name': b.slot.examiner.name if b.slot and b.slot.examiner else '',
                    'max_marks': exam.max_marks,
                    'marks_obtained': b.evaluation.total_marks,
                    'percentage': round((b.evaluation.total_marks / exam.max_marks) * 100, 2) if exam.max_marks else 0,
                    'remarks': b.evaluation.remarks,
                    'evaluation_date': b.evaluation.evaluation_date.strftime('%Y-%m-%d %H:%M:%S') if b.evaluation.evaluation_date else '',
                    'rubric_breakdown': [rs.to_dict() for rs in b.evaluation.rubric_scores]
                })

        return jsonify({'results': published}), 200

    @app.route('/api/student/profile', methods=['GET'])
    @roles_required('student')
    def get_student_profile():
        user = g.current_user
        return jsonify({'profile': user.to_dict()}), 200

    @app.route('/api/student/profile', methods=['PUT'])
    @roles_required('student')
    def update_student_profile():
        user = g.current_user
        data = request.get_json() or {}
        if 'name' in data and data['name'].strip():
            user.name = data['name'].strip()
        if 'phone' in data:
            user.phone = data['phone'].strip()
        if 'department' in data:
            user.department = data['department'].strip()

        db.session.commit()
        return jsonify({'message': 'Profile updated successfully.', 'profile': user.to_dict()}), 200

    @app.route('/api/student/export', methods=['POST'])
    @app.route('/api/student/export-csv', methods=['POST'])
    @roles_required('student')
    def trigger_export():
        user = g.current_user
        data = request.get_json(silent=True) or {}
        file_format = data.get('format', 'csv').lower()
        if file_format not in ['csv', 'html', 'pdf']:
            file_format = 'csv'

        task_uuid = str(uuid.uuid4())
        export_rec = ExportTask(
            task_id=task_uuid,
            student_id=user.id,
            file_format=file_format,
            status='pending'
        )
        db.session.add(export_rec)
        db.session.commit()

        from tasks import export_student_history_task
        try:
            export_student_history_task.delay(user.id, task_uuid, file_format)
            return jsonify({
                'message': f'Examination history export ({file_format.upper()}) job queued.',
                'task_id': task_uuid,
                'file_format': file_format,
                'status': 'pending'
            }), 202
        except Exception:
            res = export_student_history_task(user.id, task_uuid, file_format)
            return jsonify({
                'message': f'Examination history export ({file_format.upper()}) generated.',
                'task_id': task_uuid,
                'file_format': file_format,
                'status': 'completed',
                'download_url': res.get('download_url')
            }), 200

    @app.route('/api/student/export-status/<task_id>', methods=['GET'])
    @roles_required('student')
    def get_export_status(task_id):
        user = g.current_user
        task_rec = ExportTask.query.filter_by(task_id=task_id).first_or_404()
        if task_rec.student_id != user.id and user.role != 'admin':
            return jsonify({'error': 'Unauthorized to access this export task.'}), 403

        download_url = f"/api/student/download/{task_rec.file_name}" if task_rec.file_name else None
        return jsonify({
            'task_id': task_rec.task_id,
            'status': task_rec.status,
            'file_name': task_rec.file_name,
            'file_format': getattr(task_rec, 'file_format', 'csv'),
            'download_url': download_url,
            'created_at': task_rec.created_at.strftime('%Y-%m-%d %H:%M:%S') if task_rec.created_at else '',
            'completed_at': task_rec.completed_at.strftime('%Y-%m-%d %H:%M:%S') if task_rec.completed_at else None
        }), 200

    @app.route('/api/student/export-csv-direct', methods=['GET'])
    @roles_required('student')
    def export_csv_direct():
        import io, csv
        from flask import Response
        user = g.current_user

        bookings = (
            Booking.query
            .filter_by(student_id=user.id)
            .order_by(Booking.booking_date.desc())
            .all()
        )
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            'Student ID', 'Examination Name', 'Course',
            'Examination Date', 'Examiner', 'Marks Obtained', 'Booking Status'
        ])
        for b in bookings:
            slot = b.slot
            exam = slot.examination if slot else None
            course = exam.course if exam else None
            examiner = slot.examiner if slot else None
            evaluation = b.evaluation

            exam_name = exam.name if exam else 'N/A'
            course_name = f"{course.course_code} - {course.name}" if course else 'N/A'
            exam_date = slot.date.strftime('%Y-%m-%d') if slot and slot.date else 'N/A'
            examiner_name = examiner.name if examiner else 'N/A'

            if evaluation and exam and exam.results_published:
                marks_obtained = f"{evaluation.total_marks}/{exam.max_marks}"
            elif evaluation:
                marks_obtained = 'Under Review'
            else:
                marks_obtained = 'N/A'

            writer.writerow([
                user.id, exam_name, course_name,
                exam_date, examiner_name, marks_obtained, b.status
            ])

        output.seek(0)
        filename = f"student_{user.id}_exam_history_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
        return Response(
            output.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )

    @app.route('/api/student/download/<path:filename>', methods=['GET'])
    @app.route('/api/student/download-csv/<path:filename>', methods=['GET'])
    def download_export_file(filename):
        token = request.args.get('token')
        user = None
        if token:
            from auth import decode_auth_token
            payload = decode_auth_token(token)
            if payload:
                user = User.query.get(payload.get('user_id'))
        if not user:
            user = get_current_user()

        if user:
            task_rec = ExportTask.query.filter_by(file_name=filename).first()
            if task_rec and task_rec.student_id != user.id and user.role != 'admin':
                return jsonify({'error': 'Unauthorized to download this file.'}), 403
        return send_from_directory(Config.EXPORT_DIR, filename, as_attachment=True)

    @app.route('/api/tasks/run-reminders', methods=['POST'])
    @roles_required('admin')
    def trigger_reminders_manual():
        from tasks import send_daily_reminders_task
        result = send_daily_reminders_task()
        return jsonify({'message': 'Daily reminders task triggered.', 'result': result}), 200

    @app.route('/api/tasks/run-monthly-report', methods=['POST'])
    @roles_required('admin')
    def trigger_monthly_report_manual():
        from tasks import send_monthly_report_task
        result = send_monthly_report_task()
        return jsonify({'message': 'Monthly examination report task triggered.', 'result': result}), 200

    return app

app = create_app()

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
