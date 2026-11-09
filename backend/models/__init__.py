from datetime import datetime, date, time
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

exam_examiners = db.Table(
    'exam_examiners',
    db.Column('examination_id', db.Integer, db.ForeignKey('examinations.id', ondelete='CASCADE'), primary_key=True),
    db.Column('examiner_id', db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
)

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=True)
    department = db.Column(db.String(100), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    examiner_profile = db.relationship('ExaminerProfile', back_populates='user', uselist=False, cascade='all, delete-orphan')
    slots = db.relationship('ExaminationSlot', back_populates='examiner', foreign_keys='ExaminationSlot.examiner_id', cascade='all, delete-orphan')
    student_bookings = db.relationship('Booking', back_populates='student', foreign_keys='Booking.student_id', cascade='all, delete-orphan')
    examiner_evaluations = db.relationship('Evaluation', back_populates='examiner', foreign_keys='Evaluation.examiner_id', cascade='all, delete-orphan')
    student_evaluations = db.relationship('Evaluation', back_populates='student', foreign_keys='Evaluation.student_id', cascade='all, delete-orphan')
    export_tasks = db.relationship('ExportTask', back_populates='student', cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self, include_profile=True):
        data = {
            'id': self.id,
            'email': self.email,
            'name': self.name,
            'role': self.role,
            'phone': self.phone or '',
            'department': self.department or '',
            'is_active': self.is_active,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }
        if include_profile and self.role == 'examiner' and self.examiner_profile:
            data['examiner_profile'] = self.examiner_profile.to_dict()
        if self.role == 'student':
            bookings = self.student_bookings or []
            data['bookings_count'] = len(bookings)
            data['completed_count'] = len([b for b in bookings if b.status == 'Completed'])
            data['active_count'] = len([b for b in bookings if b.status in ('Booked', 'Confirmed')])
            data['cancelled_count'] = len([b for b in bookings if b.status == 'Cancelled'])
            data['bookings_details'] = [
                {
                    'id': b.id,
                    'exam_name': b.slot.examination.name if (b.slot and b.slot.examination) else 'Viva',
                    'course_code': b.slot.examination.course.course_code if (b.slot and b.slot.examination and b.slot.examination.course) else '',
                    'date': b.slot.date.strftime('%Y-%m-%d') if (b.slot and b.slot.date) else '',
                    'time': f"{b.slot.start_time} - {b.slot.end_time}" if (b.slot and b.slot.start_time) else '',
                    'examiner_name': b.slot.examiner.name if (b.slot and b.slot.examiner) else '',
                    'status': b.status
                }
                for b in bookings
            ]
        return data

class ExaminerProfile(db.Model):
    __tablename__ = 'examiner_profiles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), unique=True, nullable=False)
    department = db.Column(db.String(100), nullable=True)
    qualifications = db.Column(db.String(200), nullable=True)
    contact_details = db.Column(db.String(200), nullable=True)

    user = db.relationship('User', back_populates='examiner_profile')

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'department': self.department or '',
            'qualifications': self.qualifications or '',
            'contact_details': self.contact_details or ''
        }

class Course(db.Model):
    __tablename__ = 'courses'

    id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    department = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(20), default='active', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    examinations = db.relationship('Examination', back_populates='course', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'course_code': self.course_code,
            'name': self.name,
            'description': self.description or '',
            'department': self.department or '',
            'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'examinations_count': len(self.examinations) if self.examinations else 0
        }

class Examination(db.Model):
    __tablename__ = 'examinations'

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id', ondelete='CASCADE'), nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    exam_type = db.Column(db.String(50), default='Viva', nullable=False)
    duration = db.Column(db.Integer, default=30, nullable=False)
    max_marks = db.Column(db.Float, default=100.0, nullable=False)

    slot_creation_start = db.Column(db.Date, nullable=True)
    slot_creation_end = db.Column(db.Date, nullable=True)
    booking_start = db.Column(db.Date, nullable=True)
    booking_end = db.Column(db.Date, nullable=True)

    status = db.Column(db.String(30), default='Draft', nullable=False, index=True)
    instructions = db.Column(db.Text, nullable=True)
    results_published = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    course = db.relationship('Course', back_populates='examinations')
    rubrics = db.relationship('ExaminationRubric', back_populates='examination', cascade='all, delete-orphan')
    slots = db.relationship('ExaminationSlot', back_populates='examination', cascade='all, delete-orphan')
    assigned_examiners = db.relationship(
        'User',
        secondary=exam_examiners,
        lazy='subquery',
        backref=db.backref('assigned_examinations', lazy=True)
    )

    def is_slot_creation_open(self):
        today = date.today()
        if self.status == 'Slot Creation':
            return True
        if self.status in ['Draft', 'Closed', 'Completed']:
            return False
        if self.slot_creation_start and today < self.slot_creation_start:
            return False
        if self.slot_creation_end and today > self.slot_creation_end:
            return False
        return True

    def is_booking_open(self):
        """Allow booking when examination status is Booking Open or within active window."""
        if self.status == 'Booking Open':
            return True
        today = date.today()
        if self.booking_start and self.booking_end:
            return self.booking_start <= today <= self.booking_end
        return False

    def to_dict(self, include_details=False):
        data = {
            'id': self.id,
            'course_id': self.course_id,
            'course_code': self.course.course_code if self.course else '',
            'course_name': self.course.name if self.course else '',
            'name': self.name,
            'exam_type': self.exam_type,
            'duration': self.duration,
            'max_marks': self.max_marks,
            'slot_creation_start': self.slot_creation_start.strftime('%Y-%m-%d') if self.slot_creation_start else None,
            'slot_creation_end': self.slot_creation_end.strftime('%Y-%m-%d') if self.slot_creation_end else None,
            'booking_start': self.booking_start.strftime('%Y-%m-%d') if self.booking_start else None,
            'booking_end': self.booking_end.strftime('%Y-%m-%d') if self.booking_end else None,
            'status': self.status,
            'instructions': self.instructions or '',
            'results_published': self.results_published,
            'is_slot_creation_open': self.is_slot_creation_open(),
            'is_booking_open': self.is_booking_open(),
            'rubrics_count': len(self.rubrics) if self.rubrics else 0,
            'slots_count': len(self.slots) if self.slots else 0,
            'assigned_examiners_count': len(self.assigned_examiners) if self.assigned_examiners else 0,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None
        }
        if include_details:
            data['rubrics'] = [r.to_dict() for r in self.rubrics]
            data['assigned_examiners'] = [e.to_dict(include_profile=False) for e in self.assigned_examiners]
        return data

class ExaminationRubric(db.Model):
    __tablename__ = 'examination_rubrics'

    id = db.Column(db.Integer, primary_key=True)
    examination_id = db.Column(db.Integer, db.ForeignKey('examinations.id', ondelete='CASCADE'), nullable=False, index=True)
    criterion_name = db.Column(db.String(150), nullable=False)
    max_marks = db.Column(db.Float, nullable=False)
    weightage = db.Column(db.Float, default=1.0, nullable=False)
    description = db.Column(db.Text, nullable=True)

    examination = db.relationship('Examination', back_populates='rubrics')
    rubric_scores = db.relationship('RubricScore', back_populates='rubric', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'examination_id': self.examination_id,
            'criterion_name': self.criterion_name,
            'max_marks': self.max_marks,
            'weightage': self.weightage,
            'description': self.description or ''
        }

class ExaminationSlot(db.Model):
    __tablename__ = 'examination_slots'

    id = db.Column(db.Integer, primary_key=True)
    examination_id = db.Column(db.Integer, db.ForeignKey('examinations.id', ondelete='CASCADE'), nullable=False, index=True)
    examiner_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.String(10), nullable=False)
    end_time = db.Column(db.String(10), nullable=False)
    capacity = db.Column(db.Integer, default=1, nullable=False)
    available_seats = db.Column(db.Integer, default=1, nullable=False)
    status = db.Column(db.String(20), default='Available', nullable=False)
    meeting_link = db.Column(db.String(255), nullable=True)

    examination = db.relationship('Examination', back_populates='slots')
    examiner = db.relationship('User', back_populates='slots')
    bookings = db.relationship('Booking', back_populates='slot', cascade='all, delete-orphan')

    def update_status(self):
        """Update slot status based on available seats."""
        if self.status != 'Cancelled' and self.status != 'Completed':
            if self.available_seats <= 0:
                self.status = 'Full'
            else:
                self.status = 'Available'

    def to_dict(self):
        return {
            'id': self.id,
            'examination_id': self.examination_id,
            'examination_name': self.examination.name if self.examination else '',
            'course_department': self.examination.course.department if (self.examination and self.examination.course) else '',
            'examination_status': self.examination.status if self.examination else '',
            'course_code': self.examination.course.course_code if self.examination and self.examination.course else '',
            'course_name': self.examination.course.name if self.examination and self.examination.course else '',
            'examiner_id': self.examiner_id,
            'examiner_name': self.examiner.name if self.examiner else '',
            'examiner_department': self.examiner.department if self.examiner else '',
            'date': self.date.strftime('%Y-%m-%d') if self.date else '',
            'start_time': self.start_time,
            'end_time': self.end_time,
            'capacity': self.capacity,
            'available_seats': self.available_seats,
            'status': self.status,
            'meeting_link': self.meeting_link or '',
            'booked_count': self.capacity - self.available_seats,
            'bookings': [
                {
                    'id': b.id,
                    'student_id': b.student_id,
                    'student_name': b.student.name if b.student else '',
                    'student_email': b.student.email if b.student else '',
                    'status': b.status
                }
                for b in self.bookings
            ]
        }

class Booking(db.Model):
    __tablename__ = 'bookings'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    slot_id = db.Column(db.Integer, db.ForeignKey('examination_slots.id', ondelete='CASCADE'), nullable=False, index=True)
    booking_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    status = db.Column(db.String(20), default='Booked', nullable=False, index=True)
    rescheduled_by_admin = db.Column(db.Boolean, default=False, nullable=False)

    student = db.relationship('User', back_populates='student_bookings')
    slot = db.relationship('ExaminationSlot', back_populates='bookings')
    evaluation = db.relationship('Evaluation', back_populates='booking', uselist=False, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'student_id': self.student_id,
            'student_name': self.student.name if self.student else '',
            'student_email': self.student.email if self.student else '',
            'slot_id': self.slot_id,
            'examination_id': self.slot.examination_id if self.slot else None,
            'examination_name': self.slot.examination.name if self.slot and self.slot.examination else '',
            'course_code': self.slot.examination.course.course_code if self.slot and self.slot.examination and self.slot.examination.course else '',
            'course_name': self.slot.examination.course.name if self.slot and self.slot.examination and self.slot.examination.course else '',
            'course_department': self.slot.examination.course.department if (self.slot and self.slot.examination and self.slot.examination.course) else '',
            'examination_status': self.slot.examination.status if (self.slot and self.slot.examination) else '',
            'exam_date': self.slot.date.strftime('%Y-%m-%d') if self.slot and self.slot.date else '',
            'start_time': self.slot.start_time if self.slot else '',
            'end_time': self.slot.end_time if self.slot else '',
            'examiner_id': self.slot.examiner_id if self.slot else None,
            'examiner_name': self.slot.examiner.name if self.slot and self.slot.examiner else '',
            'meeting_link': self.slot.meeting_link if self.slot else '',
            'booking_date': self.booking_date.strftime('%Y-%m-%d %H:%M:%S') if self.booking_date else '',
            'status': self.status,
            'rescheduled_by_admin': self.rescheduled_by_admin,
            'is_evaluated': self.evaluation is not None,
            'evaluation_marks': self.evaluation.total_marks if self.evaluation else None,
            'evaluation_remarks': self.evaluation.remarks if self.evaluation else '',
            'results_published': self.slot.examination.results_published if self.slot and self.slot.examination else False
        }

class Evaluation(db.Model):
    __tablename__ = 'evaluations'

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id', ondelete='CASCADE'), unique=True, nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    examiner_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    total_marks = db.Column(db.Float, nullable=False)
    remarks = db.Column(db.Text, nullable=True)
    evaluation_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    status = db.Column(db.String(20), default='Completed', nullable=False)

    booking = db.relationship('Booking', back_populates='evaluation')
    student = db.relationship('User', foreign_keys=[student_id], back_populates='student_evaluations')
    examiner = db.relationship('User', foreign_keys=[examiner_id], back_populates='examiner_evaluations')
    rubric_scores = db.relationship('RubricScore', back_populates='evaluation', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'booking_id': self.booking_id,
            'student_id': self.student_id,
            'student_name': self.student.name if self.student else '',
            'examiner_id': self.examiner_id,
            'examiner_name': self.examiner.name if self.examiner else '',
            'examiner_department': self.examiner.department if self.examiner else '',
            'total_marks': self.total_marks,
            'remarks': self.remarks or '',
            'evaluation_date': self.evaluation_date.strftime('%Y-%m-%d %H:%M:%S') if self.evaluation_date else '',
            'status': self.status,
            'rubric_scores': [rs.to_dict() for rs in self.rubric_scores]
        }

class RubricScore(db.Model):
    __tablename__ = 'rubric_scores'

    id = db.Column(db.Integer, primary_key=True)
    evaluation_id = db.Column(db.Integer, db.ForeignKey('evaluations.id', ondelete='CASCADE'), nullable=False, index=True)
    rubric_id = db.Column(db.Integer, db.ForeignKey('examination_rubrics.id', ondelete='CASCADE'), nullable=False)
    marks_awarded = db.Column(db.Float, nullable=False)

    evaluation = db.relationship('Evaluation', back_populates='rubric_scores')
    rubric = db.relationship('ExaminationRubric', back_populates='rubric_scores')

    def to_dict(self):
        return {
            'id': self.id,
            'evaluation_id': self.evaluation_id,
            'rubric_id': self.rubric_id,
            'criterion_name': self.rubric.criterion_name if self.rubric else '',
            'max_marks': self.rubric.max_marks if self.rubric else 0,
            'weightage': self.rubric.weightage if self.rubric else 1.0,
            'marks_awarded': self.marks_awarded
        }

class DailyReminderLog(db.Model):
    __tablename__ = 'daily_reminder_logs'

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id', ondelete='CASCADE'), nullable=False)
    reminder_date = db.Column(db.String(10), nullable=False)
    sent_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

class ExportTask(db.Model):
    __tablename__ = 'export_tasks'

    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    status = db.Column(db.String(20), default='pending', nullable=False)
    file_name = db.Column(db.String(120), nullable=True)
    file_format = db.Column(db.String(10), default='csv', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    completed_at = db.Column(db.DateTime, nullable=True)

    student = db.relationship('User', back_populates='export_tasks')

    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'student_id': self.student_id,
            'status': self.status,
            'file_name': self.file_name,
            'file_format': self.file_format,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else '',
            'completed_at': self.completed_at.strftime('%Y-%m-%d %H:%M:%S') if self.completed_at else None
        }
