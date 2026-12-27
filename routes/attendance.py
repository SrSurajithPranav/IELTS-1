from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from models.db import db
from models.attendance import Attendance
from models.session import LiveSession
from utils.auth_helpers import current_user, is_staff

attendance_bp = Blueprint('attendance', __name__, url_prefix='/api/attendance')
STATUSES = ('present', 'absent', 'late')


@attendance_bp.route('/session/<int:session_id>', methods=['GET'])
@jwt_required()
def get_for_session(session_id):
    from models.user import User
    user = current_user()
    session = LiveSession.query.get_or_404(session_id)
    if user.role == 'teacher' and session.host_id != user.id:
        return jsonify({'error': 'Forbidden'}), 403
    q = Attendance.query.filter_by(session_id=session_id)
    if not is_staff(user):
        q = q.filter_by(student_id=user.id)
    elif user.role == 'teacher':
        own_ids = [u.id for u in User.query.filter_by(role='student', teacher_id=user.id).all()]
        if not own_ids:
            return jsonify([])
        q = q.filter(Attendance.student_id.in_(own_ids))
    return jsonify([r.to_dict() for r in q.all()])


@attendance_bp.route('/me', methods=['GET'])
@jwt_required()
def my_attendance():
    user = current_user()
    rows = Attendance.query.filter_by(student_id=user.id).all()
    attended = sum(1 for r in rows if r.status in ('present', 'late'))
    return jsonify({'records': [r.to_dict() for r in rows], 'attended': attended, 'total': len(rows),
                    'percent': round(100 * attended / len(rows)) if rows else None})


@attendance_bp.route('/', methods=['POST'])
@jwt_required()
def mark():
    """Teacher marks any student; a student can only check themselves in (present)."""
    user = current_user()
    data = request.get_json(silent=True) or {}
    try:
        session_id = int(data.get('session_id'))
    except (TypeError, ValueError):
        return jsonify({'error': 'session_id is required'}), 400
    session = LiveSession.query.get(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    if is_staff(user):
        from models.user import User
        try:
            student_id = int(data.get('student_id'))
        except (TypeError, ValueError):
            return jsonify({'error': 'student_id is required'}), 400
        if user.role == 'teacher':
            target = User.query.get(student_id)
            if not target or target.role != 'student' or target.teacher_id != user.id:
                return jsonify({'error': 'Forbidden'}), 403
            if session.host_id != user.id:
                return jsonify({'error': 'Forbidden'}), 403
            if session.student_id != student_id:
                from models.batch import BatchMember
                if not session.batch_id or not BatchMember.query.filter_by(
                    batch_id=session.batch_id, student_id=student_id
                ).first():
                    return jsonify({'error': 'Forbidden'}), 403
        status = data.get('status', 'present')
    else:
        from models.batch import BatchMember
        is_session_student = session.student_id == user.id
        is_batch_member = bool(session.batch_id and BatchMember.query.filter_by(
            batch_id=session.batch_id, student_id=user.id
        ).first())
        if not (is_session_student or is_batch_member):
            return jsonify({'error': 'Forbidden'}), 403
        student_id, status = user.id, 'present'
    if status not in STATUSES:
        return jsonify({'error': f'status must be one of {STATUSES}'}), 400
    row = Attendance.query.filter_by(session_id=session_id, student_id=student_id).first()
    if row:
        row.status = status
    else:
        row = Attendance(session_id=session_id, student_id=student_id, status=status)
        db.session.add(row)
    db.session.commit()
    return jsonify(row.to_dict()), 200
