from datetime import datetime, timezone
from flask import Blueprint, request, jsonify
from extensions import db
from models import ReviewTask, Resource, FactRecord

admin_bp = Blueprint("admin", __name__, url_prefix="/api/review")

@admin_bp.get("")
def list_reviews():
    page = max(1, request.args.get("page", 1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", 25, type=int)))
    p = ReviewTask.query.order_by(ReviewTask.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    rows = []
    for task in p.items:
        target = task.resource or task.fact
        rows.append({"id": task.id, "task_type": task.task_type, "status": task.status, "reason": task.reason, "resource_name": getattr(target, "name", None) or getattr(target, "source_document_name", None), "usage_rights": getattr(target, "usage_rights", None), "approval_status": getattr(target, "approval_status", None)})
    return jsonify({"success": True, "results": rows, "total": p.total, "pages": p.pages, "page": p.page})

@admin_bp.post("/<int:task_id>/complete")
def complete_review(task_id):
    task = db.session.get(ReviewTask, task_id)
    if not task:
        return jsonify({"success": False, "error": "Review task not found."}), 404
    data = request.get_json(silent=True) or {}
    decision = data.get("decision", "").strip().lower()
    notes = data.get("notes", "").strip()
    if decision not in ("approve", "reject", "needs_changes"):
        return jsonify({"success": False, "error": "Decision must be approve, reject or needs_changes."}), 400
    task.status = "Completed" if decision != "needs_changes" else "Pending"
    task.review_notes = notes
    task.completed_at = datetime.now(timezone.utc) if task.status == "Completed" else None
    if task.resource:
        task.resource.verification_status = "Verified" if decision == "approve" else ("Rejected" if decision == "reject" else "Needs Review")
        if decision == "approve" and task.resource.usage_rights == "Unknown":
            task.resource.verification_status = "Needs Review"
    if task.fact:
        task.fact.approval_status = "Approved" if decision == "approve" else ("Rejected" if decision == "reject" else "Pending Review")
        task.fact.review_notes = notes
        task.fact.reviewed_at = datetime.now(timezone.utc) if decision == "approve" else None
    db.session.commit()
    return jsonify({"success": True, "status": task.status})
