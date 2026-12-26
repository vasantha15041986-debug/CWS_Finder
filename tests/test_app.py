
import pytest
from app import create_app
from extensions import db
from models import Resource, FactRecord


@pytest.fixture()
def app(tmp_path):
    database = tmp_path / "test.db"

    test_app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database.as_posix()}",
        "GOOGLE_DRIVE_FOLDER_ID": "",
    })

    with test_app.app_context():
        db.drop_all()
        db.create_all()

        yield test_app

        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_media_search_is_paginated(client, app):
    with app.app_context():
        db.session.add(
            Resource(
                name="Elephant sample",
                resource_type="image",
                species="Asian Elephant",
                usage_rights="Unknown",
                is_active=True,
                is_simulated=False,
                drive_file_id="test-file-001"
            )
        )
        db.session.commit()

    response = client.get(
        "/api/media/search?species=Asian%20Elephant&page=1&per_page=1"
    )

    assert response.status_code == 200
    assert response.json["total_results"] == 1
    assert response.json["per_page"] == 1


def test_fact_search_does_not_invent_answers(client):
    response = client.get(
        "/api/facts/search?q=unsupported-question"
    )

    assert response.status_code == 200
    assert response.json["answer"].startswith("I do not know")
    assert response.json["results"] == []


def test_pending_fact_is_not_searchable(client, app):
    with app.app_context():
        db.session.add(
            FactRecord(
                question="How many?",
                answer="Not verified",
                source_document_name="Draft",
                source_drive_url="https://drive.google.com/file/d/example",
                approval_status="Pending Review",
                is_simulated=True
            )
        )
        db.session.commit()

    response = client.get(
        "/api/facts/search?q=How%20many"
    )

    assert response.status_code == 200
    assert response.json["results"] == []
