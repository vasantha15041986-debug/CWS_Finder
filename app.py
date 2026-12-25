import os
import threading
from pathlib import Path
from flask import Flask, jsonify, render_template, redirect, url_for, session, current_app, request, flash, Response
from sqlalchemy import text
from googleapiclient.errors import HttpError
from config import Config
from extensions import db, login_manager
from flask_login import login_user, logout_user, current_user, login_required


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)
    login_manager.init_app(app)

    from models import User, Resource, ReviewTask, SyncRun, DriveFolder
    from routes.media import media_bp
    from routes.facts import facts_bp
    from routes.admin import admin_bp
    from routes.dashboard import dashboard_bp
    app.register_blueprint(media_bp)
    app.register_blueprint(facts_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(dashboard_bp)

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (ValueError, TypeError):
            return None

    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        if request.method == "POST":
            identity = request.form.get("identity", "").strip().lower()
            password = request.form.get("password", "")
            user = User.query.filter(db.func.lower(User.email) == identity).first()
            if user and user.is_active and user.role == "admin" and user.check_password(password):
                login_user(user)
                return redirect(request.args.get("next") or url_for("indexing_page"))
            flash("Invalid administrator credentials.", "error")
        return render_template("admin_login.html")

    @app.get("/admin/logout")
    @login_required
    def admin_logout():
        logout_user()
        return redirect(url_for("home"))

    @app.get("/admin")
    def admin_page():
        return redirect(url_for("admin_login"))

    @app.get("/")
    def home():
        return render_template("index.html", active_page="dashboard")

    @app.get("/search")
    def search_page():
        return render_template("media.html")

    @app.get("/facts")
    def facts_page():
        return render_template("facts.html")

    @app.get("/indexing")
    @login_required
    def indexing_page():
        return render_template("indexing.html")

    @app.get("/review")
    def review_page():
        return render_template("review.html")


    @app.get("/api/media/<int:resource_id>/thumbnail")
    def media_thumbnail(resource_id):
        """Fetch a private Drive thumbnail server-side without exposing OAuth tokens."""
        from models import Resource
        from services.drive_service import drive_client, load_credentials
        import requests

        item = db.session.get(Resource, resource_id)
        if (not item or not item.is_active or not item.drive_file_id
                or item.resource_type != "image" or item.is_simulated
                or item.drive_file_id.startswith("SIMULATED-")):
            return "This is a sample record, not a real Google Drive image.", 404
        try:
            service = drive_client(app.config)
            meta = service.files().get(
                fileId=item.drive_file_id,
                fields="id,name,mimeType,thumbnailLink",
                supportsAllDrives=True
            ).execute()
            thumb = meta.get("thumbnailLink")
            if not thumb:
                app.logger.info("Drive did not provide thumbnailLink for resource %s", resource_id)
                return "Google Drive did not provide a thumbnail for this file", 404

            creds = load_credentials(app.config)
            if not creds or not creds.valid:
                return "Google Drive authorization is unavailable; reconnect Drive", 401

            # thumbnailLink is a short-lived Google-generated URL. Fetch it without
            # forwarding the Drive OAuth bearer token to the thumbnail host.
            upstream = requests.get(thumb, timeout=(8, 25), allow_redirects=True)
            upstream.raise_for_status()
            content_type = upstream.headers.get("Content-Type", "image/jpeg").split(";", 1)[0].lower()
            if not content_type.startswith("image/"):
                app.logger.warning("Drive thumbnail for resource %s returned %s", resource_id, content_type)
                return "Thumbnail response was not an image", 502
            return Response(
                upstream.content,
                content_type=content_type,
                headers={
                    "Cache-Control": "private, max-age=900",
                    "X-Content-Type-Options": "nosniff",
                    "Content-Disposition": "inline"
                }
            )
        except Exception:
            app.logger.exception("Thumbnail fetch failed for resource %s", resource_id)
            return "Thumbnail temporarily unavailable. Check Drive permissions and reconnect if needed.", 502

    @app.get("/health")
    def health():
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify(status="healthy", database="connected")
        except Exception:
            app.logger.exception("Database health check failed")
            return jsonify(status="error", database="disconnected"), 500

    @app.get("/api/drive/status")
    @login_required
    def drive_status():
        token_path = Path(app.config["GOOGLE_TOKEN_FILE"])
        folders = DriveFolder.query.order_by(DriveFolder.created_at.asc()).all()
        return jsonify({"connected": token_path.exists(), "folder_configured": len(folders) > 0, "folder_count": len(folders), "folders": [{"id": f.id, "folder_id": f.folder_id, "name": f.name, "active": f.is_active, "last_sync_status": f.last_sync_status, "last_sync_at": f.last_sync_at.isoformat() if f.last_sync_at else None} for f in folders], "note": "A token file alone is not proof of a valid connection; sync performs the live check."})

    @app.post("/api/drive/folders")
    @login_required
    def add_drive_folder():
        payload = request.get_json(silent=True) or {}
        folder_id = str(payload.get("folder_id", "")).strip()
        if not folder_id or len(folder_id) > 255:
            return jsonify({"success": False, "error": "Enter a valid Google Drive folder ID."}), 400
        existing = DriveFolder.query.filter_by(folder_id=folder_id).first()
        if existing:
            if not existing.is_active:
                existing.is_active = True
                db.session.commit()
            return jsonify({"success": True, "message": "This folder is already registered. It has been reactivated.", "folder_id": existing.id}), 200
        try:
            from services.drive_service import drive_client, get_drive_folder
            service = drive_client(app.config)
            details = get_drive_folder(service, folder_id)
            if details.get("mimeType") != "application/vnd.google-apps.folder":
                return jsonify({"success": False, "error": "The supplied Drive ID is not a folder."}), 400
            if details.get("trashed"):
                return jsonify({"success": False, "error": "This folder is in the Drive trash."}), 400
            folder = DriveFolder(folder_id=folder_id, name=details.get("name") or "Google Drive folder", is_active=True)
            db.session.add(folder)
            db.session.commit()
            return jsonify({"success": True, "message": "Folder added. Its files can now be indexed.", "folder_id": folder.id, "name": folder.name}), 201
        except Exception as exc:
            db.session.rollback()
            return jsonify({"success": False, "error": f"Could not access this folder: {str(exc)[:400]}"}), 400

    @app.patch("/api/drive/folders/<int:folder_pk>")
    @login_required
    def update_drive_folder(folder_pk):
        folder = db.session.get(DriveFolder, folder_pk)
        if not folder:
            return jsonify({"success": False, "error": "Folder not found."}), 404
        payload = request.get_json(silent=True) or {}
        if "active" in payload:
            folder.is_active = bool(payload["active"])
            db.session.commit()
        return jsonify({"success": True, "active": folder.is_active})

    @app.get("/api/drive/connect")
    @login_required
    def drive_connect():
        from services.drive_service import oauth_flow
        try:
            flow = oauth_flow(app.config)
            authorization_url, state = flow.authorization_url(
                access_type="offline",
                include_granted_scopes="true",
                prompt="consent"
            )
            session["google_oauth_state"] = state
            session["google_oauth_code_verifier"] = flow.code_verifier
            session.modified = True
            return redirect(authorization_url)
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 400

    @app.get("/oauth2callback")
    @login_required
    def oauth_callback():
        from services.drive_service import oauth_flow
        try:
            saved_state = session.get("google_oauth_state")
            saved_verifier = session.get("google_oauth_code_verifier")
            if not saved_state or not saved_verifier:
                return jsonify({
                    "success": False,
                    "error": "OAuth session expired or its security verifier is missing. Please click Connect Google Drive and complete authorization in the same browser session."
                }), 400

            flow = oauth_flow(app.config)
            flow.state = saved_state
            flow.code_verifier = saved_verifier
            flow.fetch_token(authorization_response=request.url)
            creds = flow.credentials

            session.pop("google_oauth_state", None)
            session.pop("google_oauth_code_verifier", None)
            token_path = Path(app.config["GOOGLE_TOKEN_FILE"])
            token_path.parent.mkdir(parents=True, exist_ok=True)
            token_path.write_text(creds.to_json(), encoding="utf-8")
            return redirect(url_for("indexing_page"))
        except Exception as exc:
            app.logger.exception("Google OAuth callback failed")
            return jsonify({"success": False, "error": str(exc)}), 400

    @app.post("/api/drive/sync")
    @login_required
    def start_drive_sync():
        from services.drive_service import drive_client
        try:
            drive_client(app.config)  # Validate OAuth before creating a job.
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 400
        active = SyncRun.query.filter(SyncRun.status.in_(["Pending", "Running"])).first()
        if active:
            return jsonify({"success": True, "message": "A synchronization is already running.", "run_id": active.id})
        folders = DriveFolder.query.filter_by(is_active=True).order_by(DriveFolder.id.asc()).all()
        if not folders:
            return jsonify({"success": False, "error": "Add at least one Google Drive folder before syncing."}), 400
        run = SyncRun(status="Pending", message=f"Queued to sync {len(folders)} connected folder(s).")
        db.session.add(run)
        db.session.commit()
        run_id = run.id
        folder_ids = [f.folder_id for f in folders]
        def worker():
            with app.app_context():
                from services.indexing_service import run_full_sync
                from services.drive_service import drive_client as make_client
                try:
                    service = make_client(app.config)
                    for folder_id in folder_ids:
                        run_full_sync(service, folder_id, run_id)
                    run = db.session.get(SyncRun, run_id)
                    if run:
                        run.status = "Completed"
                        run.finished_at = __import__("datetime").datetime.now(__import__("datetime").timezone.utc)
                        run.message = f"Completed sync for {len(folder_ids)} connected folder(s). Duplicate Drive file IDs are indexed once."
                        db.session.commit()
                except Exception:
                    app.logger.exception("Drive sync failed")
                finally:
                    db.session.remove()
        threading.Thread(target=worker, daemon=True, name=f"drive-sync-{run_id}").start()
        return jsonify({"success": True, "message": f"Synchronization started for {len(folders)} folder(s).", "run_id": run_id}), 202

    @app.get("/api/drive/sync-status")
    @login_required
    def sync_status():
        run = SyncRun.query.order_by(SyncRun.started_at.desc()).first()
        if not run:
            return jsonify({"status": "Never", "scanned": 0, "created": 0, "updated": 0, "unchanged": 0, "errors": 0})
        return jsonify({"id": run.id, "status": run.status, "scanned": run.scanned_count, "created": run.created_count, "updated": run.updated_count, "unchanged": run.unchanged_count, "errors": run.error_count, "message": run.message})

    with app.app_context():
        db.create_all()
        admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        admin_password = os.getenv("ADMIN_PASSWORD", "")
        if admin_email and admin_password and not User.query.filter_by(email=admin_email).first():
            admin_user = User(name=os.getenv("ADMIN_NAME", "CWS Administrator"), email=admin_email, role="admin", is_active=True)
            admin_user.set_password(admin_password)
            db.session.add(admin_user)
            db.session.commit()
        configured_folder = (app.config.get("GOOGLE_DRIVE_FOLDER_ID") or "").strip()
        if configured_folder and not DriveFolder.query.filter_by(folder_id=configured_folder).first():
            db.session.add(DriveFolder(folder_id=configured_folder, name="Primary Google Drive folder", is_active=True))
            db.session.commit()
    return app


def request_url():
    from flask import request
    return request.url


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=app.config.get("DEBUG", False))
