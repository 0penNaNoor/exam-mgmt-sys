from flask import Blueprint, request, jsonify, g
from datetime import datetime, date
from models import db, User, Examination, ExaminationSlot, Booking, Evaluation, ExportTask
from auth import roles_required
from cache import cache

student_bp = Blueprint('student_bp', __name__)

@student_bp.route('/api/student/dashboard-stats', methods=['GET'])
@roles_required('student')
def get_student_stats():
    user = g.current_user
    now = datetime.now()
    bookings = Booking.query.filter_by(student_id=user.id).all()
    upcoming = [b for b in bookings if b.status == 'Booked']
    published_results = [b for b in bookings if b.evaluation and b.slot and b.slot.examination.results_published]

    open_exams = [e for e in Examination.query.filter_by(status='Booking Open').all() if e.is_booking_open()]

    return jsonify({
        'upcoming_exams_count': len(upcoming),
        'available_exams_count': len(open_exams),
        'published_results_count': len(published_results)
    }), 200
