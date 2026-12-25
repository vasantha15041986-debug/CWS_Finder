from flask import Blueprint, request, jsonify
from services.fact_service import search_approved_facts

facts_bp = Blueprint("facts", __name__, url_prefix="/api/facts")

@facts_bp.get("/search")
def search_facts():
    question = request.args.get("q", "").strip()
    if len(question) < 2:
        return jsonify({"success": True, "answer": "I do not know. Enter a more specific question.", "results": []})
    matches = search_approved_facts(question)
    if not matches:
        return jsonify({"success": True, "answer": "I do not know. No matching approved, source-backed fact was found.", "results": []})
    return jsonify({"success": True, "answer": "Matching approved source records are listed below. Please check the cited source before external use.", "results": [{"question": f.question, "answer": f.answer, "source_document": f.source_document_name, "source_date": f.source_date.isoformat() if f.source_date else None, "source_url": f.source_drive_url, "external_use_approved": f.external_use_approved} for f in matches]})
