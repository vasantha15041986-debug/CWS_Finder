
from datetime import datetime, timezone, date
from functools import wraps

from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user

from extensions import db
from models import ReviewTask


admin_bp = Blueprint("admin", __name__, url_prefix="/api/review")


def admin_required(func):
    @wraps(func)
    @login_required
    def wrapper(*args, **kwargs):
        if getattr(current_user, "role", None) != "admin":
            return jsonify({
                "success": False,
                "error": "Administrator access required."
            }), 403
        return func(*args, **kwargs)
    return wrapper


def date_value(value):
    if not value:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


@admin_bp.get("")
@admin_required
def list_reviews():
    page = max(1, request.args.get("page", 1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", 25, type=int)))

    query = ReviewTask.query.filter(
        ReviewTask.status.in_(["Pending", "Needs Changes"])
    ).order_by(ReviewTask.created_at.desc())

    result = query.paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )

    rows = []

    for task in result.items:
        resource = task.resource
        fact = task.fact
        target = resource or fact

        rows.append({
            "id": task.id,
            "task_type": task.task_type,
            "status": task.status,
            "reason": task.reason,
            "resource_name": (
                getattr(target, "name", None)
                or getattr(target, "source_document_name", None)
            ),
            "resource": bool(resource),
            "usage_rights": getattr(resource, "usage_rights", None),
            "review_notes": task.review_notes or "",
            "fact": ({
                "id": fact.id, "question": fact.question, "answer": fact.answer,
                "source_document_name": fact.source_document_name,
                "source_date": date_value(fact.source_date),
                "source_drive_url": fact.source_drive_url,
            } if fact else None),
            "metadata": {
                "species": getattr(resource, "species", "") or "",
                "location": getattr(resource, "location", "") or "",
                "programme": getattr(resource, "programme", "") or "",
                "activity": getattr(resource, "activity", "") or "",
                "photographer": getattr(resource, "photographer", "") or "",
                "captured_date": date_value(
                    getattr(resource, "captured_date", None)
                )
            } if resource else None
        })

    return jsonify({
        "success": True,
        "results": rows,
        "total": result.total,
        "pages": result.pages,
        "page": result.page
    })


@admin_bp.put("/<int:task_id>/metadata")
@admin_required
def update_metadata(task_id):
    task = db.session.get(ReviewTask, task_id)

    if not task:
        return jsonify({
            "success": False,
            "error": "Review task not found."
        }), 404

    if not task.resource:
        return jsonify({
            "success": False,
            "error": "This task does not contain a media resource."
        }), 400

    data = request.get_json(silent=True) or {}
    resource = task.resource

    fields = [
        "species",
        "location",
        "programme",
        "activity",
        "photographer"
    ]

    for field in fields:
        if field in data:
            value = data[field]
            setattr(resource, field, str(value).strip() if value else "")

    if "captured_date" in data:
        raw_date = str(data["captured_date"] or "").strip()

        try:
            resource.captured_date = (
                date.fromisoformat(raw_date) if raw_date else None
            )
        except ValueError:
            return jsonify({
                "success": False,
                "error": "Enter a valid capture date."
            }), 400

    if "usage_rights" in data:
        rights = str(data["usage_rights"]).strip()

        if rights not in ["Unknown", "Approved", "Restricted"]:
            return jsonify({
                "success": False,
                "error": "Invalid usage-rights selection."
            }), 400

        resource.usage_rights = rights

    resource.verification_status = "Needs Review"
    task.status = "Pending"
    task.review_notes = "Metadata updated. Awaiting review."
    task.completed_at = None

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": "Unable to save metadata."
        }), 500

    return jsonify({
        "success": True,
        "message": "Metadata saved. The item is pending review."
    })


@admin_bp.post("/<int:task_id>/complete")
@admin_required
def complete_review(task_id):
    task = db.session.get(ReviewTask, task_id)

    if not task:
        return jsonify({
            "success": False,
            "error": "Review task not found."
        }), 404

    data = request.get_json(silent=True) or {}

    decision = str(data.get("decision", "")).strip().lower()
    notes = str(data.get("notes", "")).strip()

    if decision not in ["approve", "reject", "needs_changes"]:
        return jsonify({
            "success": False,
            "error": "Invalid review decision."
        }), 400

    # A review task must point to exactly one record type. This prevents
    # approving a media item from being mistaken for approving a fact.
    if task.fact and task.resource:
        return jsonify({"success": False, "error": "This review task is linked to both a media item and a fact. Please correct the task record before approving."}), 409
    if task.task_type == "fact" and not task.fact:
        return jsonify({"success": False, "error": "This fact review task is not linked to a fact record. No approval was saved."}), 409
    if task.task_type != "fact" and not task.resource:
        return jsonify({"success": False, "error": "This media review task is not linked to a media record."}), 409

    if decision == "approve" and task.resource:
        if task.resource.usage_rights == "Unknown":
            return jsonify({
                "success": False,
                "error": (
                    "Cannot approve this resource while usage rights "
                    "are Unknown. Verify the rights first."
                )
            }), 400

    if decision == "approve" and task.fact:
        fact = task.fact
        if not all([fact.question, fact.answer, fact.source_document_name,
                    fact.source_date, fact.source_drive_url]):
            return jsonify({"success": False, "error": "Cannot approve this fact until its question, answer, source name, publication date and original URL are complete."}), 400
        if not str(fact.source_drive_url).startswith(("https://", "http://")):
            return jsonify({"success": False, "error": "The fact needs a valid original source URL before approval."}), 400

    if decision == "needs_changes":
        task.status = "Needs Changes"
        task.completed_at = None

        if task.resource:
            task.resource.verification_status = "Needs Review"

        if task.fact:
            task.fact.approval_status = "Pending Review"
            task.fact.external_use_approved = False
            task.fact.reviewed_at = None

    elif decision == "approve":
        task.status = "Completed"
        task.completed_at = datetime.now(timezone.utc)

        if task.resource:
            task.resource.verification_status = "Verified"

        if task.fact:
            task.fact.approval_status = "Approved"
            task.fact.external_use_approved = True
            task.fact.reviewed_by_id = current_user.id
            task.fact.reviewed_at = datetime.now(timezone.utc)

    elif decision == "reject":
        task.status = "Completed"
        task.completed_at = datetime.now(timezone.utc)

        if task.resource:
            task.resource.verification_status = "Rejected"

        if task.fact:
            task.fact.approval_status = "Rejected"
            task.fact.external_use_approved = False
            task.fact.reviewed_by_id = current_user.id
            task.fact.reviewed_at = datetime.now(timezone.utc)

    task.reviewed_by_id = current_user.id
    task.review_notes = notes

    if task.fact:
        task.fact.review_notes = notes

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": "Unable to save review decision."
        }), 500

    return jsonify({
        "success": True,
        "status": task.status,
        "task_type": task.task_type,
        "fact_id": task.fact_id,
        "fact_approval_status": task.fact.approval_status if task.fact else None,
        "approved_facts": __import__("models").FactRecord.query.filter_by(approval_status="Approved").count()
    })
