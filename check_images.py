from app import create_app
from models import Resource
from extensions import db
from services.drive_service import drive_client

app = create_app()

with app.app_context():
    service = drive_client(app.config)

    images = Resource.query.filter_by(
        resource_type="image",
        is_simulated=False,
        is_active=True
    ).all()

    for item in images[:5]:
        print("\nChecking:", item.name)

        try:
            result = service.files().get(
                fileId=item.drive_file_id,
                fields="id,name,mimeType,thumbnailLink,webViewLink"
            ).execute()

            print("Drive access: SUCCESS")
            print("MIME type:", result.get("mimeType"))
            print("Thumbnail available:", bool(result.get("thumbnailLink")))
            print("Drive link available:", bool(result.get("webViewLink")))

        except Exception as e:
            print("Drive access: FAILED")
            print("Error:", str(e)[:300])