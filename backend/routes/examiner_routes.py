from flask import Blueprint, request, jsonify, g
from datetime import datetime, date
from models import db, User, Examination, ExaminationSlot, Booking, Evaluation, RubricScore, ExaminationRubric
from auth import roles_required
from cache import cache

examiner_bp = Blueprint('examiner_bp', __name__)

@examiner_bp.route('/api/examiner/dashboard-stats', methods=['GET'])
@roles_required('examiner')
def get_examiner_stats():
    user = g.current_user
    slots = ExaminationSlot.query.filter_by(examiner_id=user.id).all()
    slot_ids = [s.id for s in slots]
    bookings = Booking.query.filter(Booking.slot_id.in_(slot_ids)).all() if slot_ids else []
    pending_evals = [b for b in bookings if b.status == 'Booked' and not b.is_evaluated()]

    return jsonify({
        'assigned_exams_count': len(user.examinations),
        'slots_count': len(slots),
        'booked_students_count': len(bookings),
        'pending_evaluations_count': len(pending_evals)
    }), 200

@examiner_bp.route('/api/examiner/assigned-examinations', methods=['GET'])
@roles_required('examiner')
def get_assigned_examinations():
    user = g.current_user
    exams = user.examinations
    return jsonify({'examinations': [e.to_dict() for e in exams]}), 200
