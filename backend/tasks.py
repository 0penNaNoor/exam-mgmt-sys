import os
import csv
from datetime import datetime, date, timedelta
from celery_app import celery
from config import Config
from models import db, User, Course, Examination, ExaminationSlot, Booking, Evaluation, DailyReminderLog, ExportTask
from email_service import send_daily_reminder, send_monthly_report_email


def get_admin_recipients():
    emails = []
    if Config.ADMIN_EMAIL:
        emails.append(Config.ADMIN_EMAIL)
    if Config.MAIL_USERNAME and '@' in Config.MAIL_USERNAME:
        emails.append(Config.MAIL_USERNAME)
    return list(set(emails))

def get_flask_app():
    """Lazy import and create Flask application for Celery background tasks."""
    try:
        from flask import current_app
        if current_app:
            return current_app._get_current_object()
    except Exception:
        pass
    from app import create_app
    return create_app()

@celery.task(name='tasks.send_daily_reminders_task')
def send_daily_reminders_task():
    """
    Scheduled Job A: Daily Examination Reminders.
    Identifies students with upcoming examination bookings in the next 24-48 hours.
    Sends reminder email with Exam name, date/time, examiner, and instructions.
    Prevents duplicate reminders using DailyReminderLog.
    """
    app = get_flask_app()
    with app.app_context():
        today = date.today()
        tomorrow = today + timedelta(days=1)
        target_dates = [today, tomorrow]

        upcoming_bookings = (
            Booking.query
            .join(ExaminationSlot, Booking.slot_id == ExaminationSlot.id)
            .filter(
                Booking.status == 'Booked',
                ExaminationSlot.date.in_(target_dates)
            )
            .all()
        )

        sent_count = 0
        date_str = today.strftime('%Y-%m-%d')

        for booking in upcoming_bookings:

            already_sent = DailyReminderLog.query.filter_by(
                booking_id=booking.id,
                reminder_date=date_str
            ).first()

            if already_sent:
                continue

            student = booking.student
            slot = booking.slot
            exam = slot.examination
            examiner = slot.examiner

            success = send_daily_reminder(
                student_name=student.name,
                student_email=student.email,
                exam_name=exam.name,
                exam_date=slot.date.strftime('%Y-%m-%d'),
                start_time=slot.start_time,
                end_time=slot.end_time,
                examiner_name=examiner.name,
                instructions=exam.instructions,
                meeting_link=slot.meeting_link
            )

            log_entry = DailyReminderLog(
                booking_id=booking.id,
                reminder_date=date_str
            )
            db.session.add(log_entry)
            sent_count += 1

        # Send Daily Reminders Summary Report to Administrator with full statistics
        from email_service import send_email
        admin_recipients = get_admin_recipients()

        booking_rows = ""
        for b in upcoming_bookings:
            booking_rows += f"<tr><td style='padding: 6px; border: 1px solid #dee2e6;'>{b.student.name} ({b.student.email})</td><td style='padding: 6px; border: 1px solid #dee2e6;'>{b.slot.examination.name}</td><td style='padding: 6px; border: 1px solid #dee2e6;'>{b.slot.date} ({b.slot.start_time} - {b.slot.end_time})</td><td style='padding: 6px; border: 1px solid #dee2e6;'>{b.slot.examiner.name}</td></tr>"

        table_html = f'''
        <table style="width: 100%; border-collapse: collapse; margin-top: 15px; font-size: 13px;">
            <tr style="background: #f8f9fa;">
                <th style="padding: 6px; border: 1px solid #dee2e6; text-align: left;">Student</th>
                <th style="padding: 6px; border: 1px solid #dee2e6; text-align: left;">Examination</th>
                <th style="padding: 6px; border: 1px solid #dee2e6; text-align: left;">Date & Time</th>
                <th style="padding: 6px; border: 1px solid #dee2e6; text-align: left;">Examiner</th>
            </tr>
            {booking_rows if booking_rows else "<tr><td colspan='4' style='padding: 8px; text-align: center; color: #6c757d;'>No upcoming student bookings scheduled for today or tomorrow.</td></tr>"}
        </table>
        '''

        admin_summary_html = f'''
        <div style="font-family: Arial, sans-serif; max-width: 650px; margin: auto; padding: 20px; border: 1px solid #dee2e6; border-radius: 8px;">
            <h2 style="color: #198754; margin-top: 0;">Daily Examination Reminders Dispatch Summary</h2>
            <p>Hello Administrator,</p>
            <p>The automated Celery daily examination reminder task was executed at <strong>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</strong>.</p>
            
            <table style="width: 100%; border-collapse: collapse; margin: 15px 0;">
                <tr style="background: #f8f9fa;"><td style="padding: 8px; border: 1px solid #dee2e6; font-weight: bold;">Target Examination Dates:</td><td style="padding: 8px; border: 1px solid #dee2e6;">Today ({today}) & Tomorrow ({tomorrow})</td></tr>
                <tr><td style="padding: 8px; border: 1px solid #dee2e6; font-weight: bold;">Upcoming Bookings Found:</td><td style="padding: 8px; border: 1px solid #dee2e6;"><strong>{len(upcoming_bookings)}</strong></td></tr>
                <tr style="background: #f8f9fa;"><td style="padding: 8px; border: 1px solid #dee2e6; font-weight: bold;">Email Reminders Dispatched:</td><td style="padding: 8px; border: 1px solid #dee2e6; color: #198754;"><strong>{sent_count}</strong></td></tr>
            </table>

            <h4 style="margin-bottom: 5px;">Upcoming Examination Schedule (Today & Tomorrow):</h4>
            {table_html}

            <p style="margin-top: 20px; font-size: 12px; color: #6c757d;">
                This automated dispatch notification is sent to verified portal administrators.<br>
                Host System: MAD-2 Examination Management Portal
            </p>
        </div>
        '''
        for a_email in admin_recipients:
            send_email(a_email, "Daily Examination Reminders Dispatch Summary", admin_summary_html)

        db.session.commit()
        return {'status': 'success', 'reminders_sent': sent_count}

@celery.task(name='tasks.send_monthly_report_task')
def send_monthly_report_task():
    """
    Scheduled Job B: Monthly Examination Report.
    Generates monthly examination statistics (number of exams conducted,
    participants, examiners involved, completed bookings, pending evaluations)
    and delivers an HTML report to Admin via email.
    """
    app = get_flask_app()
    with app.app_context():
        total_exams = Examination.query.count()
        completed_exams = Examination.query.filter_by(status='Completed').count()
        total_students = User.query.filter_by(role='student').count()
        total_examiners = User.query.filter_by(role='examiner').count()
        total_slots = ExaminationSlot.query.count()
        total_bookings = Booking.query.count()
        completed_bookings = Booking.query.filter_by(status='Completed').count()
        total_evaluations = Evaluation.query.count()
        pending_evaluations = Booking.query.filter(
            Booking.status == 'Booked'
        ).count()

        examiners = User.query.filter_by(role='examiner').all()
        examiner_stats = []
        for ex in examiners:
            slots_count = len(ex.slots)
            evals_count = len(ex.examiner_evaluations)
            examiner_stats.append({
                'name': ex.name,
                'email': ex.email,
                'department': ex.department or 'N/A',
                'slots_created': slots_count,
                'evaluations_completed': evals_count
            })

        examiner_stats.sort(key=lambda x: x['evaluations_completed'], reverse=True)

        examiner_rows = "".join([
            f"<tr><td style='padding: 8px; border: 1px solid #dee2e6;'>{ex['name']}</td>"
            f"<td style='padding: 8px; border: 1px solid #dee2e6;'>{ex['department']}</td>"
            f"<td style='padding: 8px; border: 1px solid #dee2e6; text-align: center;'>{ex['slots_created']}</td>"
            f"<td style='padding: 8px; border: 1px solid #dee2e6; text-align: center;'><strong>{ex['evaluations_completed']}</strong></td></tr>"
            for ex in examiner_stats[:10]
        ])

        now_str = datetime.utcnow().strftime('%B %Y')
        report_html = f"""
        <div style="font-family: Arial, sans-serif; max-width: 750px; margin: auto; padding: 25px; border: 1px solid #ddd; border-radius: 8px; background: #ffffff;">
            <div style="background: #0d6efd; color: white; padding: 15px 20px; border-radius: 6px; margin-bottom: 20px;">
                <h2 style="margin: 0;">Monthly Examination Performance Report</h2>
                <p style="margin: 5px 0 0 0; opacity: 0.9;">Period: {now_str} | Generated by Celery Beat</p>
            </div>

            <h3>1. Core Summary Metrics</h3>
            <table style="width: 100%; border-collapse: collapse; margin-bottom: 25px;">
                <tr style="background: #f8f9fa;">
                    <th style="padding: 10px; border: 1px solid #dee2e6; text-align: left;">Metric</th>
                    <th style="padding: 10px; border: 1px solid #dee2e6; text-align: right;">Count</th>
                </tr>
                <tr><td style="padding: 8px; border: 1px solid #dee2e6;">Total Registered Students</td><td style="padding: 8px; border: 1px solid #dee2e6; text-align: right;"><strong>{total_students}</strong></td></tr>
                <tr><td style="padding: 8px; border: 1px solid #dee2e6;">Total Active Examiners</td><td style="padding: 8px; border: 1px solid #dee2e6; text-align: right;"><strong>{total_examiners}</strong></td></tr>
                <tr><td style="padding: 8px; border: 1px solid #dee2e6;">Total Examinations Configured</td><td style="padding: 8px; border: 1px solid #dee2e6; text-align: right;"><strong>{total_exams}</strong></td></tr>
                <tr><td style="padding: 8px; border: 1px solid #dee2e6;">Completed Examinations</td><td style="padding: 8px; border: 1px solid #dee2e6; text-align: right;"><strong>{completed_exams}</strong></td></tr>
                <tr><td style="padding: 8px; border: 1px solid #dee2e6;">Total Examination Slots Created</td><td style="padding: 8px; border: 1px solid #dee2e6; text-align: right;"><strong>{total_slots}</strong></td></tr>
                <tr><td style="padding: 8px; border: 1px solid #dee2e6;">Total Student Bookings</td><td style="padding: 8px; border: 1px solid #dee2e6; text-align: right;"><strong>{total_bookings}</strong></td></tr>
                <tr><td style="padding: 8px; border: 1px solid #dee2e6;">Completed Bookings</td><td style="padding: 8px; border: 1px solid #dee2e6; text-align: right;"><strong>{completed_bookings}</strong></td></tr>
                <tr><td style="padding: 8px; border: 1px solid #dee2e6;">Evaluations Completed</td><td style="padding: 8px; border: 1px solid #dee2e6; text-align: right;"><strong>{total_evaluations}</strong></td></tr>
                <tr><td style="padding: 8px; border: 1px solid #dee2e6;">Pending Bookings / Evaluations</td><td style="padding: 8px; border: 1px solid #dee2e6; text-align: right; color: #dc3545;"><strong>{pending_evaluations}</strong></td></tr>
            </table>

            <h3>2. Top Active Examiners & Workload</h3>
            <table style="width: 100%; border-collapse: collapse; margin-bottom: 25px;">
                <tr style="background: #f8f9fa;">
                    <th style="padding: 8px; border: 1px solid #dee2e6; text-align: left;">Examiner Name</th>
                    <th style="padding: 8px; border: 1px solid #dee2e6; text-align: left;">Department</th>
                    <th style="padding: 8px; border: 1px solid #dee2e6; text-align: center;">Slots Created</th>
                    <th style="padding: 8px; border: 1px solid #dee2e6; text-align: center;">Evaluations Completed</th>
                </tr>
                {examiner_rows if examiner_rows else "<tr><td colspan='4' style='padding: 10px; text-align: center;'>No examiner activity recorded yet.</td></tr>"}
            </table>

            <div style="border-top: 1px solid #eee; padding-top: 15px; color: #6c757d; font-size: 13px;">
                This automated report was compiled by the MAD-2 Examination Portal Celery Worker.<br>
                Recipient: {Config.ADMIN_EMAIL}
            </div>
        </div>
        """

        for a_email in get_admin_recipients():
            send_monthly_report_email(a_email, report_html)
        return {
            'status': 'success',
            'total_exams': total_exams,
            'total_students': total_students,
            'completed_bookings': completed_bookings,
            'total_evaluations': total_evaluations
        }

def escape_pdf_text(text):
    if text is None:
        return ''
    text = str(text)
    return text.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')

def generate_pdf_export(student, bookings, file_path):
    content_lines = [
        'BT /F2 16 Tf 40 800 Td (MAD-2 Examination Management Portal) Tj ET',
        'BT /F2 12 Tf 40 780 Td (Student Examination History Report) Tj ET',
        f'BT /F1 10 Tf 40 755 Td (Student: {escape_pdf_text(student.name)} | Email: {escape_pdf_text(student.email)} | ID: {student.id}) Tj ET',
        '0.9 0.9 0.9 rg 40 725 515 20 re f',
        '0 0 0 rg',
        'BT /F2 9 Tf 45 731 Td (Examination) Tj 190 731 Td (Course) Tj 270 731 Td (Date) Tj 340 731 Td (Examiner) Tj 430 731 Td (Marks) Tj 490 731 Td (Status) Tj ET',
        '0.7 0.7 0.7 RG 1 w 40 725 m 555 725 l S'
    ]

    y = 705
    completed_count = 0
    total_marks_obtained = 0.0

    if not bookings:
        content_lines.append(f'BT /F1 9 Tf 45 {y} Td (No examination bookings found for this student.) Tj ET')
        y -= 20
    else:
        for b in bookings:
            if y < 80:
                break
            slot = b.slot
            exam = slot.examination if slot else None
            course = exam.course if exam else None
            examiner = slot.examiner if slot else None
            evaluation = b.evaluation

            exam_name = exam.name[:22] if exam else 'N/A'
            course_code = course.course_code[:12] if course else 'N/A'
            exam_date = slot.date.strftime('%Y-%m-%d') if slot and slot.date else 'N/A'
            examiner_name = examiner.name[:14] if examiner else 'N/A'

            if evaluation and exam and exam.results_published:
                marks_str = f"{evaluation.total_marks}/{exam.max_marks}"
                completed_count += 1
                total_marks_obtained += evaluation.total_marks
            elif evaluation:
                marks_str = "Under Review"
                completed_count += 1
            else:
                marks_str = "N/A"

            status_str = b.status

            content_lines.append(
                f'BT /F1 9 Tf 45 {y} Td ({escape_pdf_text(exam_name)}) Tj '
                f'190 {y} Td ({escape_pdf_text(course_code)}) Tj '
                f'270 {y} Td ({escape_pdf_text(exam_date)}) Tj '
                f'340 {y} Td ({escape_pdf_text(examiner_name)}) Tj '
                f'430 {y} Td ({escape_pdf_text(marks_str)}) Tj '
                f'490 {y} Td ({escape_pdf_text(status_str)}) Tj ET'
            )
            content_lines.append(f'0.85 0.85 0.85 RG 0.5 w 40 {y-3} m 555 {y-3} l S')
            y -= 22

    content_lines.append(
        f'BT /F2 10 Tf 40 {max(y - 15, 50)} Td (Summary: {len(bookings)} bookings recorded. Completed: {completed_count}.) Tj ET'
    )

    stream_content = '\n'.join(content_lines).encode('latin-1', errors='replace')
    stream_len = len(stream_content)

    body = bytearray()
    offsets = []

    def add_obj(obj_str):
        offsets.append(len(body))
        body.extend(obj_str.encode('latin-1'))

    body.extend(b'%PDF-1.4\n')
    add_obj('1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n')
    add_obj('2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n')
    add_obj('3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>\nendobj\n')
    add_obj('4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n')
    add_obj('5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n')

    offsets.append(len(body))
    stream_obj = f'6 0 obj\n<< /Length {stream_len} >>\nstream\n'.encode('latin-1') + stream_content + b'\nendstream\nendobj\n'
    body.extend(stream_obj)

    xref_offset = len(body)
    body.extend(f'xref\n0 {len(offsets) + 1}\n0000000000 65535 f \n'.encode('latin-1'))
    for off in offsets:
        body.extend(f'{off:010d} 00000 n \n'.encode('latin-1'))
    body.extend(f'trailer\n<< /Size {len(offsets) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n'.encode('latin-1'))

    with open(file_path, 'wb') as f:
        f.write(body)

def generate_html_export(student, bookings, file_path):
    rows = []
    completed_count = 0
    for b in bookings:
        slot = b.slot
        exam = slot.examination if slot else None
        course = exam.course if exam else None
        examiner = slot.examiner if slot else None
        evaluation = b.evaluation

        exam_name = exam.name if exam else 'N/A'
        course_code = course.course_code if course else 'N/A'
        course_name = course.name if course else 'N/A'
        exam_date = slot.date.strftime('%Y-%m-%d') if slot and slot.date else 'N/A'
        start_time = slot.start_time if slot else 'N/A'
        end_time = slot.end_time if slot else 'N/A'
        examiner_name = examiner.name if examiner else 'N/A'
        max_marks = exam.max_marks if exam else 'N/A'

        if evaluation and exam and exam.results_published:
            marks_str = f"{evaluation.total_marks} / {max_marks}"
            remarks = evaluation.remarks or ''
            results_pub = 'Yes'
            completed_count += 1
        elif evaluation:
            marks_str = 'Under Review'
            remarks = 'Evaluation completed, awaiting publication'
            results_pub = 'No'
            completed_count += 1
        else:
            marks_str = 'N/A'
            remarks = 'Not evaluated yet'
            results_pub = 'No'

        rows.append(f"""
        <tr>
            <td>{exam_name}</td>
            <td>{course_code} - {course_name}</td>
            <td>{exam_date}</td>
            <td>{start_time} - {end_time}</td>
            <td>{examiner_name}</td>
            <td><strong>{marks_str}</strong></td>
            <td>{b.status}</td>
            <td>{remarks}</td>
            <td>{results_pub}</td>
        </tr>
        """)

    table_rows = "".join(rows) if rows else '<tr><td colspan="9" style="text-align:center; padding: 20px; color: #666;">No examination records found for this student.</td></tr>'

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Examination History - {student.name}</title>
    <style>
        body {{ font-family: Arial, sans-serif; background-color: #ffffff; color: #212529; margin: 40px; }}
        h1, h2, h3 {{ color: #111; margin-bottom: 6px; }}
        .header {{ border-bottom: 2px solid #198754; padding-bottom: 12px; margin-bottom: 20px; }}
        .meta {{ font-size: 14px; color: #555; margin-bottom: 20px; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 15px; font-size: 13px; }}
        th, td {{ border: 1px solid #dee2e6; padding: 10px; text-align: left; }}
        th {{ background-color: #f8f9fa; font-weight: bold; color: #333; }}
        tr:nth-child(even) {{ background-color: #fafafa; }}
        .summary {{ margin-top: 25px; padding: 12px 18px; border: 1px solid #dee2e6; background-color: #fcfcfc; font-size: 14px; }}
        @media print {{ body {{ margin: 0; }} }}
    </style>
</head>
<body>
    <div class="header">
        <h2>MAD-2 Examination Management Portal</h2>
        <h3>Student Examination History Report</h3>
    </div>
    <div class="meta">
        <strong>Student:</strong> {student.name} &nbsp;|&nbsp;
        <strong>Email:</strong> {student.email} &nbsp;|&nbsp;
        <strong>Department:</strong> {student.department or 'N/A'} &nbsp;|&nbsp;
        <strong>Export Date:</strong> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}
    </div>
    <table>
        <thead>
            <tr>
                <th>Examination</th>
                <th>Course</th>
                <th>Date</th>
                <th>Time</th>
                <th>Examiner</th>
                <th>Marks</th>
                <th>Status</th>
                <th>Remarks</th>
                <th>Results Published</th>
            </tr>
        </thead>
        <tbody>
            {table_rows}
        </tbody>
    </table>
    <div class="summary">
        <strong>Summary:</strong> Total Bookings: {len(bookings)} | Completed Evaluations: {completed_count}
    </div>
</body>
</html>"""

    with open(file_path, mode='w', encoding='utf-8') as f:
        f.write(html_content)

@celery.task(name='tasks.export_student_history_task')
def export_student_history_task(student_id, task_id, file_format='csv'):
    app = get_flask_app()
    with app.app_context():
        export_record = ExportTask.query.filter_by(task_id=task_id).first()
        if export_record:
            export_record.status = 'processing'
            db.session.commit()

        student = db.session.get(User, student_id)
        if not student:
            if export_record:
                export_record.status = 'failed'
                db.session.commit()
            return {'status': 'failed', 'error': 'Student not found'}

        bookings = (
            Booking.query
            .filter_by(student_id=student_id)
            .order_by(Booking.booking_date.desc())
            .all()
        )

        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        ext = file_format.lower()
        if ext not in ['csv', 'html', 'pdf']:
            ext = 'csv'

        file_name = f"student_{student_id}_exam_history_{timestamp}.{ext}"
        file_path = Config.EXPORT_DIR / file_name

        try:
            if ext == 'csv':
                with open(file_path, mode='w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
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
                            student.id, exam_name, course_name,
                            exam_date, examiner_name, marks_obtained, b.status
                        ])

            elif ext == 'html':
                generate_html_export(student, bookings, file_path)

            elif ext == 'pdf':
                generate_pdf_export(student, bookings, file_path)

            if export_record:
                export_record.status = 'completed'
                export_record.file_name = file_name
                export_record.file_format = ext
                export_record.completed_at = datetime.utcnow()
                db.session.commit()

            return {
                'status': 'completed',
                'task_id': task_id,
                'file_name': file_name,
                'file_format': ext,
                'download_url': f'/api/student/download/{file_name}',
                'records_exported': len(bookings)
            }

        except Exception as e:
            if export_record:
                export_record.status = 'failed'
                db.session.commit()
            return {'status': 'failed', 'error': str(e)}
