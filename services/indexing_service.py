"""Incremental, page-at-a-time Drive metadata indexing."""
from datetime import datetime, timezone
from sqlalchemy import select
from extensions import db
from models import Resource, DriveFileSnapshot, SyncRun, ReviewTask, DriveFolder
from services.drive_service import classify_mime, list_drive_files


def parse_dt(value):
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def index_drive_page(service, folder_id, page_token=None, run_id=None):
    response = list_drive_files(service, folder_id, page_token)
    created = updated = unchanged = errors = duplicates = 0
    child_folders = []
    for item in response.get("files", []):
        # A savepoint prevents one bad file from rolling back other files on this page.
        try:
            with db.session.begin_nested():
                file_id = item["id"]
                if item.get("mimeType") == "application/vnd.google-apps.folder":
                    child_folders.append(file_id)
                    continue
                modified = parse_dt(item.get("modifiedTime"))
                fingerprint = "|".join(str(item.get(k, "")) for k in ("name", "mimeType", "modifiedTime", "size", "md5Checksum", "webViewLink", "parents", "description"))
                snapshot = db.session.execute(select(DriveFileSnapshot).where(DriveFileSnapshot.drive_file_id == file_id)).scalar_one_or_none()
                resource = db.session.execute(select(Resource).where(Resource.drive_file_id == file_id)).scalar_one_or_none()
                if snapshot and snapshot.fingerprint == fingerprint and resource:
                    snapshot.last_seen_at = datetime.now(timezone.utc)
                    unchanged += 1
                    continue

                checksum = item.get("md5Checksum")
                # If a separate Drive upload has identical content, map its snapshot
                # to the existing canonical resource rather than creating a duplicate.
                if resource is None and checksum:
                    canonical = db.session.execute(select(Resource).where(
                        Resource.checksum == checksum, Resource.is_active.is_(True)
                    ).order_by(Resource.id.asc())).scalars().first()
                    if canonical:
                        if snapshot:
                            snapshot.fingerprint = fingerprint
                            snapshot.drive_modified_time = modified
                            snapshot.resource = None
                            snapshot.last_seen_at = datetime.now(timezone.utc)
                        else:
                            db.session.add(DriveFileSnapshot(drive_file_id=file_id, fingerprint=fingerprint, drive_modified_time=modified, resource=None))
                        existing_task = ReviewTask.query.filter_by(resource_id=canonical.id, task_type="possible_duplicate", status="Pending").first()
                        if not existing_task:
                            db.session.add(ReviewTask(resource_id=canonical.id, task_type="possible_duplicate", reason=f"A separate Drive file has matching checksum: {item.get('name', 'Unnamed file')} (Drive ID {file_id}). Review before treating it as a separate asset.", status="Pending"))
                        duplicates += 1
                        continue

                values = {
                    "name": item.get("name") or "Untitled file",
                    "mime_type": item.get("mimeType"),
                    "resource_type": classify_mime(item.get("mimeType", "")),
                    "drive_url": item.get("webViewLink") or f"https://drive.google.com/open?id={file_id}",
                    "drive_parent_id": (item.get("parents") or [None])[0],
                    "drive_modified_time": modified,
                    "file_size_bytes": int(item["size"]) if str(item.get("size", "")).isdigit() else None,
                    "checksum": checksum,
                    "description": item.get("description"),
                    "usage_rights": "Unknown",
                    "metadata_status": "Pending",
                    "verification_status": "Needs Review",
                    "is_simulated": False,
                    "is_active": True,
                    "last_indexed_at": datetime.now(timezone.utc),
                }
                if resource:
                    for key, value in values.items():
                        setattr(resource, key, value)
                    updated += 1
                else:
                    resource = Resource(drive_file_id=file_id, **values)
                    db.session.add(resource)
                    db.session.flush()
                    db.session.add(ReviewTask(resource_id=resource.id, task_type="metadata", reason="New Drive item requires metadata and rights review.", status="Pending"))
                    created += 1
                if snapshot:
                    snapshot.fingerprint = fingerprint
                    snapshot.drive_modified_time = modified
                    snapshot.resource = resource
                    snapshot.last_seen_at = datetime.now(timezone.utc)
                else:
                    db.session.add(DriveFileSnapshot(drive_file_id=file_id, fingerprint=fingerprint, drive_modified_time=modified, resource=resource))
        except Exception:
            errors += 1
    db.session.commit()
    if run_id:
        run = db.session.get(SyncRun, run_id)
        if run:
            run.scanned_count += len(response.get("files", []))
            run.created_count += created
            run.updated_count += updated
            run.unchanged_count += unchanged
            run.error_count += errors
            run.message = f"Latest page: {duplicates} possible duplicate upload(s) mapped to existing resources."
            run.page_token = response.get("nextPageToken")
            db.session.commit()
    return {"created": created, "updated": updated, "unchanged": unchanged, "errors": errors, "duplicates": duplicates, "next_page_token": response.get("nextPageToken"), "child_folders": child_folders}


def run_full_sync(service, folder_id, run_id):
    """Walk the selected folder tree one Drive page at a time."""
    run = db.session.get(SyncRun, run_id)
    if not run:
        return
    run.status = "Running"
    db.session.commit()
    # Queue holds only folder IDs, never media bytes or the full file inventory.
    folders = [folder_id]
    visited = set()
    try:
        while folders:
            current_folder = folders.pop(0)
            if current_folder in visited:
                continue
            visited.add(current_folder)
            token = None
            while True:
                result = index_drive_page(service, current_folder, token, run_id)
                for child_id in result.get("child_folders", []):
                    if child_id not in visited:
                        folders.append(child_id)
                token = result["next_page_token"]
                if not token:
                    break
        run = db.session.get(SyncRun, run_id)
        run.status = "Completed"
        run.finished_at = datetime.now(timezone.utc)
        run.message = f"Indexed metadata across {len(visited)} folder(s). Original files were not modified."
        root = DriveFolder.query.filter_by(folder_id=folder_id).first()
        if root:
            root.last_sync_at = datetime.now(timezone.utc)
            root.last_sync_status = "Completed"
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        run = db.session.get(SyncRun, run_id)
        if run:
            run.status = "Failed"
            run.finished_at = datetime.now(timezone.utc)
            run.message = str(exc)[:1000]
            root = DriveFolder.query.filter_by(folder_id=folder_id).first()
            if root:
                root.last_sync_at = datetime.now(timezone.utc)
                root.last_sync_status = "Failed"
            db.session.commit()
        raise
