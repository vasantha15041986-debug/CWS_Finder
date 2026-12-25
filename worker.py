"""Durable indexing worker. Run separately using: python worker.py"""
import time
from app import create_app
from extensions import db
from models import SyncRun
from services.drive_service import drive_client
from services.indexing_service import run_full_sync

app = create_app()
def main():
    print("CWS Finder 2.0 worker running. Ctrl+C stops safely; committed pages are retained.")
    with app.app_context():
        while True:
            run = SyncRun.query.filter(SyncRun.status.in_(["Pending","Running"])).order_by(SyncRun.started_at.asc()).first()
            if not run:
                time.sleep(3); continue
            run_id = run.id
            try:
                run_full_sync(drive_client(app.config), run_id)
            except Exception as exc:
                db.session.rollback()
                current = db.session.get(SyncRun, run_id)
                if current:
                    current.status = "Pending"; current.message = f"Worker paused; restart to resume. {str(exc)[:600]}"
                    db.session.commit()
                print(f"Run {run_id} paused: {exc}")
            finally:
                db.session.remove()
if __name__ == "__main__": main()
