import sys
from datetime import date, timedelta
from app import create_app
from config import Config
from models import db, User, Course, Examination, ExaminationRubric, ExaminationSlot, ExaminerProfile, Booking

def init_database(seed_demo=False):
    app = create_app()
    with app.app_context():

        db.create_all()
        print("Database tables initialized successfully.")

        admin_email = Config.ADMIN_EMAIL
        admin = User.query.filter_by(email=admin_email).first()
        if not admin:
            admin = User(
                name=Config.ADMIN_NAME,
                email=admin_email,
                role='admin',
                department='Examination Controller Office',
                phone='9876543210',
                is_active=True
            )
            admin.set_password(Config.ADMIN_PASSWORD)
            db.session.add(admin)
            db.session.commit()
            print(f"Predefined Admin created: {admin_email} (Password: {Config.ADMIN_PASSWORD})")
        else:
            print(f"Predefined Admin already exists: {admin_email}")

        if seed_demo:
            print("Seeding demo academic data...")

            c1 = Course.query.filter_by(course_code='CS2001').first()
            if not c1:
                c1 = Course(
                    course_code='CS2001',
                    name='Modern Application Development II',
                    description='Advanced web architectures, Flask API, VueJS, Celery, and Redis integration.',
                    department='Computer Science',
                    status='active'
                )
                c2 = Course(
                    course_code='CS2002',
                    name='Database Management Systems',
                    description='Relational model, SQL, indexing, transaction processing, and normalization.',
                    department='Computer Science',
                    status='active'
                )
                db.session.add_all([c1, c2])
                db.session.commit()
                print("Courses seeded: CS2001, CS2002")

            examiner_email = 'examiner@examportal.com'
            examiner = User.query.filter_by(email=examiner_email).first()
            if not examiner:
                examiner = User(
                    name='Dr. Alan Turing',
                    email=examiner_email,
                    role='examiner',
                    department='Computer Science & Engineering',
                    phone='9123456780',
                    is_active=True
                )
                examiner.set_password('examiner123')
                db.session.add(examiner)
                db.session.commit()

                profile = ExaminerProfile(
                    user_id=examiner.id,
                    department='Computer Science & Engineering',
                    qualifications='Ph.D. in Computer Science',
                    contact_details='Room 402, CS Block, IIT Madras Campus'
                )
                db.session.add(profile)
                db.session.commit()
                print(f"Demo Examiner seeded: {examiner_email} (Password: examiner123)")

            student_email = 'student@examportal.com'
            student = User.query.filter_by(email=student_email).first()
            if not student:
                student = User(
                    name='Rahul Sharma',
                    email=student_email,
                    role='student',
                    department='Computer Science',
                    phone='9988776655',
                    is_active=True
                )
                student.set_password('student123')
                db.session.add(student)
                db.session.commit()
                print(f"Demo Student seeded: {student_email} (Password: student123)")

            exam = Examination.query.filter_by(name='MAD-2 Project Viva & Demo').first()
            today = date.today()
            if not exam and c1:
                exam = Examination(
                    course_id=c1.id,
                    name='MAD-2 Project Viva & Demo',
                    exam_type='Project Demo',
                    duration=30,
                    max_marks=100.0,
                    slot_creation_start=today - timedelta(days=5),
                    slot_creation_end=today + timedelta(days=10),
                    booking_start=today - timedelta(days=3),
                    booking_end=today + timedelta(days=7),
                    status='Booking Open',
                    instructions='Please keep your working application running locally and webcam turned on.',
                    results_published=False
                )
                exam.assigned_examiners.append(examiner)
                db.session.add(exam)
                db.session.commit()

                r1 = ExaminationRubric(
                    examination_id=exam.id,
                    criterion_name='System Architecture & Code Quality',
                    max_marks=30.0,
                    weightage=0.3,
                    description='Cleanliness of Flask APIs, Vue components, and database models.'
                )
                r2 = ExaminationRubric(
                    examination_id=exam.id,
                    criterion_name='Feature Demonstration & Functionality',
                    max_marks=40.0,
                    weightage=0.4,
                    description='Working RBAC, slot booking, evaluations, and background jobs.'
                )
                r3 = ExaminationRubric(
                    examination_id=exam.id,
                    criterion_name='Technical Defense & System Architecture',
                    max_marks=30.0,
                    weightage=0.3,
                    description='Ability to explain Celery tasks, Redis caching, and architectural choices.'
                )
                db.session.add_all([r1, r2, r3])
                db.session.commit()
                print("Demo Examination with rubrics seeded.")

                slot1 = ExaminationSlot(
                    examination_id=exam.id,
                    examiner_id=examiner.id,
                    date=today + timedelta(days=1),
                    start_time='10:00',
                    end_time='10:30',
                    capacity=1,
                    available_seats=1,
                    status='Available',
                    meeting_link='https://meet.google.com/mad2-demo-slot1'
                )
                slot2 = ExaminationSlot(
                    examination_id=exam.id,
                    examiner_id=examiner.id,
                    date=today + timedelta(days=1),
                    start_time='11:00',
                    end_time='11:30',
                    capacity=1,
                    available_seats=1,
                    status='Available',
                    meeting_link='https://meet.google.com/mad2-demo-slot2'
                )
                db.session.add_all([slot1, slot2])
                db.session.commit()
                print("Demo Examination Slots seeded.")

        print("Initialization complete.")

if __name__ == '__main__':
    seed = '--seed-demo' in sys.argv
    init_database(seed_demo=seed)
