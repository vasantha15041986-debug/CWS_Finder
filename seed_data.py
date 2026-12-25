
from datetime import date

from app import app
from extensions import db
from models import Resource


sample_records = [
    {
        "drive_file_id": "SIMULATED-CWS-001",
        "name": "Asian Elephant in Forest",
        "mime_type": "image/jpeg",
        "resource_type": "image",
        "species": "Asian Elephant",
        "location": "Bandipur",
        "programme": "Wildlife Conservation",
        "activity": "Elephant Monitoring",
        "photographer": "Simulated Photographer",
        "captured_date": date(2025, 5, 10),
        "description": "Simulated elephant observation record.",
        "usage_rights": "Unknown",
        "verification_status": "Pending",
        "is_simulated": True,
        "is_active": True
    },
    {
        "drive_file_id": "SIMULATED-CWS-002",
        "name": "Bengal Tiger Observation",
        "mime_type": "image/jpeg",
        "resource_type": "image",
        "species": "Bengal Tiger",
        "location": "Nagarhole",
        "programme": "Tiger Conservation",
        "activity": "Camera Trap Monitoring",
        "photographer": "Simulated Photographer",
        "captured_date": date(2025, 6, 15),
        "description": "Simulated tiger observation record.",
        "usage_rights": "Unknown",
        "verification_status": "Pending",
        "is_simulated": True,
        "is_active": True
    },
    {
        "drive_file_id": "SIMULATED-CWS-003",
        "name": "Indian Leopard in Western Ghats",
        "mime_type": "image/jpeg",
        "resource_type": "image",
        "species": "Indian Leopard",
        "location": "Western Ghats",
        "programme": "Wildlife Research",
        "activity": "Wildlife Observation",
        "photographer": "Simulated Photographer",
        "captured_date": date(2025, 7, 20),
        "description": "Simulated leopard observation record.",
        "usage_rights": "Unknown",
        "verification_status": "Pending",
        "is_simulated": True,
        "is_active": True
    },
    {
        "drive_file_id": "SIMULATED-CWS-004",
        "name": "Spotted Deer Observation",
        "mime_type": "image/jpeg",
        "resource_type": "image",
        "species": "Spotted Deer",
        "location": "Bannerghatta",
        "programme": "Biodiversity Monitoring",
        "activity": "Habitat Monitoring",
        "photographer": "Simulated Photographer",
        "captured_date": date(2025, 8, 12),
        "description": "Simulated deer observation record.",
        "usage_rights": "Unknown",
        "verification_status": "Pending",
        "is_simulated": True,
        "is_active": True
    }
]


def add_sample_records():

    with app.app_context():

        added = 0
        skipped = 0

        for record in sample_records:

            existing = Resource.query.filter_by(
                drive_file_id=record["drive_file_id"]
            ).first()

            if existing:
                skipped += 1
                continue

            new_resource = Resource(**record)

            db.session.add(new_resource)
            added += 1

        db.session.commit()

        print("--------------------------------")
        print("CWS FINDER - SAMPLE DATA")
        print("--------------------------------")
        print("Records added:", added)
        print("Existing records skipped:", skipped)
        print("Total sample records:", len(sample_records))
        print("--------------------------------")


if __name__ == "__main__":
    add_sample_records()
