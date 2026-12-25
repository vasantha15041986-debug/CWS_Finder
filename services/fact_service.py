from sqlalchemy import or_
from models import FactRecord


def search_approved_facts(question, limit=10):
    """Only reviewed, approved, source-backed facts may be returned."""
    term = f"%{question.strip()}%"
    query = FactRecord.query.filter(
        FactRecord.approval_status == "Approved",
        FactRecord.source_document_name.isnot(None),
        FactRecord.source_drive_url.isnot(None),
    ).filter(or_(FactRecord.question.ilike(term), FactRecord.answer.ilike(term)))
    return query.order_by(FactRecord.updated_at.desc()).limit(min(max(limit, 1), 25)).all()
