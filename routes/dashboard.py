from flask import Blueprint, jsonify
from models import Resource, ReviewTask, FactRecord, SyncRun

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api")

@dashboard_bp.get("/dashboard-stats")
def dashboard_stats():
    real_resources = Resource.query.filter(
        Resource.is_active.is_(True),
        Resource.is_simulated.is_(False),
        Resource.drive_file_id.isnot(None),
        ~Resource.drive_file_id.like("SIMULATED-%")
    )
    return jsonify({
        "total_resources": real_resources.count(),
        "total_images": real_resources.filter(Resource.resource_type == "image").count(),
        "total_videos": real_resources.filter(Resource.resource_type == "video").count(),
        "total_documents": real_resources.filter(Resource.resource_type == "document").count(),
        "pending_reviews": ReviewTask.query.filter_by(status="Pending").count(),
        "approved_facts": FactRecord.query.filter_by(approval_status="Approved").count(),
        "last_sync": (SyncRun.query.order_by(SyncRun.started_at.desc()).first().status if SyncRun.query.count() else "Never")
    })
