from datetime import date, datetime, timezone
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from extensions import db
from models import FactRecord, ReviewTask
from services.fact_service import search_approved_facts

facts_bp = Blueprint("facts", __name__, url_prefix="/api/facts")


def admin_ok():
    return getattr(current_user, "role", None) == "admin"


def fact_payload(f):
    return {
        "id": f.id, "question": f.question, "answer": f.answer,
        "source_document": f.source_document_name,
        "source_date": f.source_date.isoformat() if f.source_date else None,
        "source_url": f.source_drive_url,
        "approval_status": f.approval_status,
        "external_use_approved": f.external_use_approved,
        "review_notes": f.review_notes,
    }


@facts_bp.get("")
@login_required
def list_facts():
    if not admin_ok():
        return jsonify({"success": False, "error": "Administrator access required."}), 403
    rows = FactRecord.query.order_by(FactRecord.created_at.desc()).all()
    return jsonify({"success": True, "results": [fact_payload(f) for f in rows]})


@facts_bp.post("")
@login_required
def create_fact():
    if not admin_ok():
        return jsonify({"success": False, "error": "Administrator access required."}), 403
    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()
    answer = str(data.get("answer", "")).strip()
    source = str(data.get("source_document_name", "")).strip()
    url = str(data.get("source_drive_url", "")).strip()
    raw_date = str(data.get("source_date", "")).strip()
    if not all([question, answer, source, url, raw_date]):
        return jsonify({"success": False, "error": "Question, answer, source document, publication date and original link are required."}), 400
    try:
        parsed_date = date.fromisoformat(raw_date)
    except ValueError:
        return jsonify({"success": False, "error": "Enter the source date in YYYY-MM-DD format."}), 400
    if not url.startswith(("https://", "http://")):
        return jsonify({"success": False, "error": "Enter a valid original source URL."}), 400
    fact = FactRecord(question=question, answer=answer, source_document_name=source,
                      source_date=parsed_date, source_drive_url=url,
                      approval_status="Pending Review", external_use_approved=False)
    db.session.add(fact)
    db.session.flush()
    task = ReviewTask(fact_id=fact.id, task_type="fact", reason="New source-backed fact submitted for human verification.")
    db.session.add(task)
    db.session.commit()
    return jsonify({"success": True, "message": "Fact saved and sent to Review Centre for approval.", "fact": fact_payload(fact)}), 201


@facts_bp.put("/<int:fact_id>")
@login_required
def update_fact(fact_id):
    if not admin_ok():
        return jsonify({"success": False, "error": "Administrator access required."}), 403
    fact = db.session.get(FactRecord, fact_id)
    if not fact:
        return jsonify({"success": False, "error": "Fact not found."}), 404
    data = request.get_json(silent=True) or {}
    for field in ("question", "answer", "source_document_name", "source_drive_url"):
        if field in data:
            setattr(fact, field, str(data[field] or "").strip())
    if "source_date" in data:
        try:
            fact.source_date = date.fromisoformat(str(data["source_date"])) if data["source_date"] else None
        except ValueError:
            return jsonify({"success": False, "error": "Enter the source date in YYYY-MM-DD format."}), 400
    if not all([fact.question, fact.answer, fact.source_document_name, fact.source_date, fact.source_drive_url]):
        return jsonify({"success": False, "error": "All fact and source fields are required."}), 400
    fact.approval_status = "Pending Review"
    fact.external_use_approved = False
    fact.reviewed_at = None
    task = ReviewTask.query.filter_by(fact_id=fact.id).order_by(ReviewTask.created_at.desc()).first()
    if not task or task.status == "Completed":
        task = ReviewTask(fact_id=fact.id, task_type="fact", reason="Updated fact requires a fresh human review.")
        db.session.add(task)
    else:
        task.status = "Pending"
        task.review_notes = "Fact updated. Awaiting review."
        task.completed_at = None
    db.session.commit()
    return jsonify({"success": True, "message": "Fact updated and returned to Review Centre."})


@facts_bp.get("/search")
def search_facts():
    question = request.args.get("q", "").strip()
    if len(question) < 2:
        return jsonify({"success": True, "answer": "I do not know. Enter a more specific question.", "results": []})
    matches = search_approved_facts(question)
    if not matches:
        return jsonify({"success": True, "answer": "I do not know. No matching approved, source-backed fact was found.", "results": []})
    return jsonify({"success": True, "answer": "Matching approved source records are listed below. Please check the cited source before external use.", "results": [fact_payload(f) for f in matches]})
