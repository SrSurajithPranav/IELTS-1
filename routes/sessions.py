"""
routes/sessions.py
Live session management using Jitsi Meet (100% free, no account needed).
Group sessions get a shared room. Solo sessions get a private room.
Recorded sessions stored as Cloudinary URLs.
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.db import db
from models.session import LiveSession, SessionRecording
from models.user import User
from datetime import datetime
import secrets

sessions_bp = Blueprint("sessions", __name__, url_prefix="/api/sessions")


def _jitsi_room(name: str) -> str:
    """Generate a Jitsi Meet URL. Free, no signup, works in browser."""
    safe = name.lower().replace(" ", "-")
    return f"https://meet.jit.si/ielts-{safe}"


@sessions_bp.route("/", methods=["POST"])
@jwt_required()
def create_session():
    uid = int(get_jwt_identity())
    user = User.query.get(uid)
    if not user or user.role not in ("admin", "teacher"):
        return jsonify({"error": "Admin/Teacher only"}), 403

    data = request.get_json(silent=True) or {}
    if not data.get("title"):
        return jsonify({"error": "title is required"}), 400
    session_type = data.get("session_type", "group")
    if session_type not in ("group", "solo"):
        return jsonify({"error": "session_type must be group or solo"}), 400
    try:
        student_id = int(data["student_id"]) if data.get("student_id") is not None else None
        batch_id = int(data["batch_id"]) if data.get("batch_id") is not None else None
    except (TypeError, ValueError):
        return jsonify({"error": "student_id and batch_id must be integers"}), 400
    if session_type == "solo" and not student_id:
        return jsonify({"error": "student_id is required for a solo session"}), 400
    if session_type == "group" and student_id:
        return jsonify({"error": "student_id is only valid for a solo session"}), 400
    if student_id:
        student = User.query.get(student_id)
        if not student or student.role != "student":
            return jsonify({"error": "Student not found"}), 404
        if user.role == "teacher" and student.teacher_id != uid:
            return jsonify({"error": "Forbidden"}), 403
    if batch_id:
        from models.batch import Batch, BatchMember
        batch = Batch.query.get(batch_id)
        if not batch:
            return jsonify({"error": "Batch not found"}), 404
        if user.role == "teacher":
            member_ids = {m.student_id for m in BatchMember.query.filter_by(batch_id=batch_id).all()}
            if not member_ids or any(User.query.get(sid).teacher_id != uid for sid in member_ids if User.query.get(sid)):
                return jsonify({"error": "Forbidden"}), 403
    room_token = secrets.token_hex(4)
    room_name = f"{data.get('title', 'class').replace(' ','-')}-{room_token}"

    session = LiveSession(
        title=data["title"],
        host_id=uid,
        batch_id=batch_id,
        student_id=student_id,
        session_type=session_type,
        scheduled_at=datetime.fromisoformat(data["scheduled_at"]) if data.get("scheduled_at") else datetime.utcnow(),
        jitsi_room=room_name,
        jitsi_url=_jitsi_room(room_name),
        topic=data.get("topic", ""),
    )
    db.session.add(session)
    db.session.commit()
    return jsonify(session.to_dict()), 201


@sessions_bp.route("/", methods=["GET"])
@jwt_required()
def list_sessions():
    uid = int(get_jwt_identity())
    user = User.query.get(uid)
    if user.role == "admin":
        sessions = LiveSession.query.order_by(LiveSession.scheduled_at.desc()).all()
    elif user.role == "teacher":
        sessions = LiveSession.query.filter_by(host_id=uid).order_by(LiveSession.scheduled_at.desc()).all()
    else:
        # student sees their batch sessions + solo sessions assigned to them
        from models.batch import BatchMember
        batch_ids = [m.batch_id for m in BatchMember.query.filter_by(student_id=uid).all()]
        sessions = LiveSession.query.filter(
            db.or_(
                LiveSession.student_id == uid,
                LiveSession.batch_id.in_(batch_ids)
            )
        ).order_by(LiveSession.scheduled_at.desc()).all()
    return jsonify([s.to_dict() for s in sessions])


@sessions_bp.route("/<int:session_id>", methods=["GET"])
@jwt_required()
def get_session(session_id):
    uid = int(get_jwt_identity())
    user = User.query.get(uid)
    session = LiveSession.query.get_or_404(session_id)
    if user.role == "teacher":
        if session.host_id != uid:
            return jsonify({"error": "Forbidden"}), 403
    elif user.role != "admin":
        from models.batch import BatchMember
        batch_ids = [m.batch_id for m in BatchMember.query.filter_by(student_id=uid).all()]
        allowed = session.student_id == uid or (session.batch_id in batch_ids if batch_ids else False)
        if not allowed:
            return jsonify({"error": "Forbidden"}), 403
    return jsonify(session.to_dict())


@sessions_bp.route("/<int:session_id>/recording", methods=["POST"])
@jwt_required()
def add_recording(session_id):
    """Teacher/admin uploads/links a recording after the session."""
    uid = int(get_jwt_identity())
    user = User.query.get(uid)
    if not user or user.role not in ("admin", "teacher"):
        return jsonify({"error": "Admin/Teacher only"}), 403
    session = LiveSession.query.get_or_404(session_id)
    if user.role == "teacher" and session.host_id != uid:
        return jsonify({"error": "Forbidden"}), 403

    data = request.get_json(silent=True) or {}
    if not data.get("url"):
        return jsonify({"error": "url is required"}), 400
    rec = SessionRecording(
        session_id=session_id,
        title=data.get("title", "Session Recording"),
        url=data["url"],          # Cloudinary URL or YouTube/Drive link
        duration_min=data.get("duration_min", 0),
        uploaded_by=uid,
    )
    db.session.add(rec)
    db.session.commit()
    return jsonify(rec.to_dict()), 201


@sessions_bp.route("/recordings", methods=["GET"])
@jwt_required()
def list_recordings():
    uid = int(get_jwt_identity())
    user = User.query.get(uid)
    if user.role == "admin":
        recs = SessionRecording.query.order_by(SessionRecording.id.desc()).all()
    elif user.role == "teacher":
        session_ids = [s.id for s in LiveSession.query.filter_by(host_id=uid).all()]
        recs = SessionRecording.query.filter(SessionRecording.session_id.in_(session_ids)).all() if session_ids else []
    else:
        from models.batch import BatchMember
        batch_ids = [m.batch_id for m in BatchMember.query.filter_by(student_id=uid).all()]
        session_ids = [s.id for s in LiveSession.query.filter(
            db.or_(LiveSession.student_id == uid, LiveSession.batch_id.in_(batch_ids))
        ).all()]
        recs = SessionRecording.query.filter(SessionRecording.session_id.in_(session_ids)).all() if session_ids else []
    return jsonify([r.to_dict() for r in recs])
