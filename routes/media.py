from flask import Blueprint, request, jsonify
from sqlalchemy import or_

from models import Resource

media_bp = Blueprint("media", __name__)


@media_bp.route("/api/media/search", methods=["GET"])
def search_media():
    try:
        # Read all search filters
        keyword = request.args.get("q", "").strip()
        species = request.args.get("species", "").strip()
        location = request.args.get("location", "").strip()
        programme = request.args.get("programme", "").strip()
        activity = request.args.get("activity", "").strip()
        photographer = request.args.get("photographer", "").strip()
        year = request.args.get("year", "").strip()
        rights = request.args.get("rights", "").strip()
        verification = request.args.get("verification", "").strip()
        media_type = request.args.get("type", "").strip().lower()

        # Pagination validation
        page = max(1, int(request.args.get("page", 1)))
        per_page = min(
            max(1, int(request.args.get("per_page", 20))),
            100
        )

        allowed_types = [
            "image", "video", "document", "audio", "other"
        ]

        if media_type and media_type not in allowed_types:
            return jsonify({
                "success": False,
                "error": "Invalid media type."
            }), 400

        # Start with active resources
        query = Resource.query.filter(
            Resource.is_active.is_(True),
            Resource.is_simulated.is_(False),
            Resource.drive_file_id.isnot(None),
            ~Resource.drive_file_id.like("SIMULATED-%")
        )

        # General keyword search
        if keyword:
            term = f"%{keyword}%"

            query = query.filter(
                or_(
                    Resource.name.ilike(term),
                    Resource.species.ilike(term),
                    Resource.location.ilike(term),
                    Resource.programme.ilike(term),
                    Resource.activity.ilike(term),
                    Resource.description.ilike(term)
                )
            )

        # Species filter
        if species:
            query = query.filter(
                Resource.species.ilike(f"%{species}%")
            )

        # Location filter
        if location:
            query = query.filter(
                Resource.location.ilike(f"%{location}%")
            )

        # Programme filter
        if programme:
            query = query.filter(
                Resource.programme.ilike(f"%{programme}%")
            )

        # Activity filter
        if activity:
            query = query.filter(
                Resource.activity.ilike(f"%{activity}%")
            )

        if photographer:
            query = query.filter(Resource.photographer.ilike(f"%{photographer}%"))
        if year.isdigit():
            query = query.filter(Resource.year == int(year))
        if rights:
            query = query.filter(Resource.usage_rights == rights)
        if verification:
            query = query.filter(Resource.verification_status == verification)

        # Media type filter
        if media_type:
            query = query.filter(
                Resource.resource_type == media_type
            )

        # Count matching records
        total_results = query.count()

        # Fetch only the requested page
        pagination = (
            query
            .order_by(Resource.name.asc(), Resource.id.asc())
            .paginate(
                page=page,
                per_page=per_page,
                error_out=False
            )
        )

        results = []

        for item in pagination.items:
            results.append({
                "id": item.id,
                "name": item.name,
                "resource_type": item.resource_type,
                "mime_type": item.mime_type,
                "species": item.species,
                "location": item.location,
                "programme": item.programme,
                "activity": item.activity,
                "photographer": item.photographer,
                "captured_date": (
                    item.captured_date.isoformat()
                    if item.captured_date else None
                ),
                "drive_url": item.drive_url,
                "thumbnail_url": f"/api/media/{item.id}/thumbnail" if item.resource_type == "image" else None,
                "year": item.year,
                "usage_rights": item.usage_rights,
                "verification_status": item.verification_status,
                "is_simulated": item.is_simulated
            })

        return jsonify({
            "success": True,
            "total_results": total_results,
            "page": page,
            "per_page": per_page,
            "total_pages": pagination.pages,
            "results": results
        })

    except ValueError:
        return jsonify({
            "success": False,
            "error": "Page and per_page must be numbers."
        }), 400

    except Exception:
        import logging
        logging.exception("Media search failed")

        return jsonify({
            "success": False,
            "error": "An internal search error occurred."
        }), 500