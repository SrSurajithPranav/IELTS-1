import json
from functools import lru_cache
from pathlib import Path

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from models.db import db
from models.practice_attempt import PracticeAttempt
from utils.content_validator import (
    normalize_text,
    validate_listening_section,
    validate_reading_passage,
)

practice_bp = Blueprint("practice", __name__, url_prefix="/api/practice")
_CURATED_BANK_PATH = Path(__file__).resolve().parents[1] / "data" / "curated_ielts_bank.json"


@lru_cache(maxsize=1)
def _load_bank():
    try:
        with _CURATED_BANK_PATH.open(encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _validated_reading_passages():
    passages = []
    for passage in _load_bank().get("reading", []):
        ok, _ = validate_reading_passage(passage)
        if ok:
            passages.append(passage)
    return passages


def _validated_listening_sections():
    sections = []
    for section in _load_bank().get("listening", []):
        ok, _ = validate_listening_section(section)
        if ok:
            sections.append(section)
    return sections


def _reading_questions(limit, question_type=None):
    questions = []
    for passage in _validated_reading_passages():
        for item in passage.get("questions", []):
            if question_type and item.get("question_type") != question_type:
                continue
            questions.append({
                "id": f"{passage.get('id')}-Q{item.get('question_number')}",
                "module": passage.get("module", "Academic"),
                "passage_title": passage.get("passage_title", ""),
                "passage_text": passage.get("passage_text", ""),
                "question_number": item.get("question_number"),
                "question_type": item.get("question_type", "short_answer"),
                "prompt": item.get("prompt", ""),
                "options": item.get("options") or [],
            })
            if len(questions) >= limit:
                return questions
    return questions


def _listening_questions(limit, section_num=None):
    questions = []
    for section in _validated_listening_sections():
        if section_num is not None and section.get("section") != section_num:
            continue
        for item in section.get("questions", []):
            questions.append({
                "id": f"{section.get('id')}-Q{item.get('question_number')}",
                "section": section.get("section"),
                "context_type": section.get("context_type", ""),
                "scenario": section.get("scenario", ""),
                "audio_url": section.get("audio_url"),
                "transcript": section.get("transcript", ""),
                "question_number": item.get("question_number"),
                "question_type": item.get("question_type", "short_answer"),
                "prompt": item.get("prompt", ""),
                "options": item.get("options") or [],
            })
            if len(questions) >= limit:
                return questions
    return questions


def _answer_index(skill):
    answers = {}
    if skill == "reading":
        for passage in _validated_reading_passages():
            for item in passage.get("questions", []):
                key = f"{passage.get('id')}-Q{item.get('question_number')}"
                answers[key] = {
                    "answer": str(item.get("answer", "")).strip(),
                    "explanation": item.get("explanation", ""),
                }
    elif skill == "listening":
        for section in _validated_listening_sections():
            for item in section.get("questions", []):
                key = f"{section.get('id')}-Q{item.get('question_number')}"
                answers[key] = {
                    "answer": str(item.get("answer", "")).strip(),
                    "explanation": item.get("explanation", ""),
                    "transcript": section.get("transcript", ""),
                }
    return answers


def _normalise(value):
    return normalize_text(value)


@practice_bp.route("/questions", methods=["GET"])
@jwt_required()
def questions():
    skill = (request.args.get("skill") or "reading").strip().lower()
    question_type = (request.args.get("question_type") or "").strip().lower() or None
    section_raw = request.args.get("section")
    section_num = None
    if section_raw not in (None, ""):
        try:
            section_num = int(section_raw)
        except (TypeError, ValueError):
            return jsonify({"error": "section must be an integer"}), 400
    try:
        limit = max(1, min(int(request.args.get("limit", 15)), 40))
    except (TypeError, ValueError):
        return jsonify({"error": "limit must be an integer"}), 400

    bank = _load_bank()
    metadata = bank.get("metadata", {})

    if skill == "reading":
        items = _reading_questions(limit, question_type=question_type)
        if not items:
            return jsonify({"error": "Reading question bank is unavailable"}), 503
        return jsonify({
            "available": True,
            "skill": skill,
            "questions": items,
            "total_available": len(_answer_index("reading")),
            "source": metadata.get("source", "IELTSPro Curated Practice Bank"),
            "scoring": "server-side exact answer matching with case and whitespace normalization",
        })

    if skill == "listening":
        items = _listening_questions(limit, section_num=section_num)
        if not items:
            return jsonify({"error": "Listening question bank is unavailable"}), 503
        has_licensed_audio = any(bool(item.get("audio_url")) for item in items)
        return jsonify({
            "available": True,
            "skill": skill,
            "has_licensed_audio": has_licensed_audio,
            "audio_status": "licensed_audio" if has_licensed_audio else "missing_licensed_audio",
            "audio_notice": (
                "Official licensed audio recordings are not yet configured for these sections. "
                "A practice script reader (browser TTS) is available as a study aid, not as a substitute for genuine IELTS audio."
            ) if not has_licensed_audio else "",
            "questions": items,
            "total_available": len(_answer_index("listening")),
            "source": metadata.get("source", "IELTSPro Curated Practice Bank"),
            "scoring": "server-side exact answer matching with case and whitespace normalization",
        })

    return jsonify({"error": "skill must be reading or listening"}), 400


@practice_bp.route("/attempts", methods=["GET"])
@jwt_required()
def list_attempts():
    uid = int(get_jwt_identity())
    rows = (
        PracticeAttempt.query.filter_by(user_id=uid)
        .order_by(PracticeAttempt.completed_at.desc())
        .limit(50)
        .all()
    )
    return jsonify([row.to_dict() for row in rows])


@practice_bp.route("/attempts", methods=["POST"])
@jwt_required()
def submit_attempt():
    uid = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    skill = (data.get("skill") or "").strip().lower()
    if skill not in ("reading", "listening"):
        return jsonify({"error": "skill must be reading or listening"}), 400

    question_ids = data.get("question_ids")
    answers = data.get("answers")
    if not isinstance(question_ids, list) or not question_ids:
        return jsonify({"error": "question_ids must be a non-empty list"}), 400
    if not isinstance(answers, dict):
        return jsonify({"error": "answers must be an object keyed by question id"}), 400

    answer_key = _answer_index(skill)
    unknown = [str(question_id) for question_id in question_ids if str(question_id) not in answer_key]
    if unknown:
        return jsonify({"error": "One or more question ids are not in the active question bank"}), 400

    unique_ids = list(dict.fromkeys(str(question_id) for question_id in question_ids))
    correct = sum(
        _normalise(answers.get(question_id)) == _normalise(answer_key[question_id]["answer"])
        for question_id in unique_ids
    )
    attempt = PracticeAttempt(
        user_id=uid,
        skill=skill,
        question_ids=json.dumps(unique_ids),
        answers=json.dumps({question_id: str(answers.get(question_id, "")) for question_id in unique_ids}),
        score=correct,
        total=len(unique_ids),
        time_spent_seconds=data.get("time_spent_seconds"),
    )
    db.session.add(attempt)
    db.session.commit()

    result = attempt.to_dict()
    result["results"] = [
        {
            "id": question_id,
            "correct": _normalise(answers.get(question_id)) == _normalise(answer_key[question_id]["answer"]),
            "correct_answer": answer_key[question_id]["answer"],
            "user_answer": answers.get(question_id, ""),
            "explanation": answer_key[question_id]["explanation"],
            **({"transcript": answer_key[question_id]["transcript"]} if skill == "listening" else {}),
        }
        for question_id in unique_ids
    ]
    return jsonify(result), 201
