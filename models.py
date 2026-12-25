from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db


def utc_now():
    return datetime.now(timezone.utc)


# ==========================================
# 1. USER MODEL
# ==========================================

class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)

    role = db.Column(db.String(30), default="viewer", nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


# ==========================================
# 2. RESOURCE MODEL
# Stores metadata and links, not original files
# ==========================================

class Resource(db.Model):
    __tablename__ = "resources"

    id = db.Column(db.Integer, primary_key=True)

    drive_file_id = db.Column(
        db.String(255), unique=True, index=True
    )

    name = db.Column(db.String(500), nullable=False, index=True)
    mime_type = db.Column(db.String(150))
    resource_type = db.Column(db.String(30), index=True)

    drive_url = db.Column(db.Text)
    drive_parent_id = db.Column(db.String(255), index=True)
    drive_modified_time = db.Column(db.DateTime(timezone=True))
    file_size_bytes = db.Column(db.BigInteger)
    checksum = db.Column(db.String(128), index=True)

    # Descriptive metadata
    programme = db.Column(db.String(255), index=True)
    species = db.Column(db.String(255), index=True)
    location = db.Column(db.String(255), index=True)
    activity = db.Column(db.String(255))
    photographer = db.Column(db.String(255))
    captured_date = db.Column(db.Date)
    year = db.Column(db.Integer, index=True)
    description = db.Column(db.Text)

    # Rights and verification
    usage_rights = db.Column(
        db.String(40), default="Unknown", nullable=False
    )
    rights_notes = db.Column(db.Text)

    metadata_status = db.Column(
        db.String(40), default="Pending", nullable=False
    )
    verification_status = db.Column(
        db.String(40), default="Needs Review", nullable=False
    )

    is_simulated = db.Column(db.Boolean, default=False, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    last_indexed_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

    __table_args__ = (
        db.Index("ix_resource_type_year", "resource_type", "year"),
        db.Index("ix_resource_programme_species", "programme", "species"),
        db.Index("ix_resource_location_date", "location", "captured_date"),
    )


# ==========================================
# 3. FACT MODEL
# Only approved, sourced information is searchable
# ==========================================

class FactRecord(db.Model):
    __tablename__ = "fact_records"

    id = db.Column(db.Integer, primary_key=True)

    question = db.Column(db.Text, nullable=False)
    answer = db.Column(db.Text, nullable=False)

    source_document_name = db.Column(db.String(500), nullable=False)
    source_date = db.Column(db.Date)
    source_drive_file_id = db.Column(db.String(255), index=True)
    source_drive_url = db.Column(db.Text)

    approval_status = db.Column(
        db.String(40), default="Pending Review", nullable=False
    )
    external_use_approved = db.Column(
        db.Boolean, default=False, nullable=False
    )

    reviewed_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    reviewed_at = db.Column(db.DateTime(timezone=True))
    review_notes = db.Column(db.Text)

    is_simulated = db.Column(db.Boolean, default=False, nullable=False)

    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

    reviewer = db.relationship("User", foreign_keys=[reviewed_by_id])


# ==========================================
# 4. DRIVE FILE SNAPSHOT
# Helps detect new and changed Drive files
# ==========================================

class DriveFileSnapshot(db.Model):
    __tablename__ = "drive_file_snapshots"

    id = db.Column(db.Integer, primary_key=True)

    drive_file_id = db.Column(
        db.String(255), unique=True, nullable=False, index=True
    )

    fingerprint = db.Column(db.String(255), index=True)
    drive_modified_time = db.Column(db.DateTime(timezone=True))
    last_seen_at = db.Column(db.DateTime(timezone=True), default=utc_now)

    resource_id = db.Column(
        db.Integer, db.ForeignKey("resources.id", ondelete="SET NULL"),
        nullable=True
    )

    resource = db.relationship("Resource")


# ==========================================
# 5. SYNC RUN MODEL
# Tracks indexing operations
# ==========================================

class SyncRun(db.Model):
    __tablename__ = "sync_runs"

    id = db.Column(db.Integer, primary_key=True)

    status = db.Column(db.String(40), default="Pending", nullable=False)

    started_at = db.Column(db.DateTime(timezone=True), default=utc_now)
    finished_at = db.Column(db.DateTime(timezone=True))

    scanned_count = db.Column(db.Integer, default=0)
    created_count = db.Column(db.Integer, default=0)
    updated_count = db.Column(db.Integer, default=0)
    unchanged_count = db.Column(db.Integer, default=0)
    error_count = db.Column(db.Integer, default=0)

    page_token = db.Column(db.Text)
    message = db.Column(db.Text)

    started_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    started_by = db.relationship("User")


# ==========================================
# 6. REVIEW TASK MODEL
# For human verification of uncertain metadata
# ==========================================

class ReviewTask(db.Model):
    __tablename__ = "review_tasks"

    id = db.Column(db.Integer, primary_key=True)

    resource_id = db.Column(db.Integer, db.ForeignKey("resources.id"))
    fact_id = db.Column(db.Integer, db.ForeignKey("fact_records.id"))

    task_type = db.Column(db.String(50), nullable=False)
    reason = db.Column(db.Text)

    status = db.Column(db.String(40), default="Pending", nullable=False)

    assigned_to_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    reviewed_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    review_notes = db.Column(db.Text)

    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)
    completed_at = db.Column(db.DateTime(timezone=True))

    resource = db.relationship("Resource")
    fact = db.relationship("FactRecord")
    assigned_to = db.relationship("User", foreign_keys=[assigned_to_id])
    reviewer = db.relationship("User", foreign_keys=[reviewed_by_id])


# ==========================================
# 7. AUDIT LOG MODEL
# Records important system actions
# ==========================================

class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    action = db.Column(db.String(120), nullable=False)
    entity_type = db.Column(db.String(80))
    entity_id = db.Column(db.String(100))
    details = db.Column(db.Text)

    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)

    user = db.relationship("User")


# ==========================================
# 8. CONNECTED DRIVE FOLDERS
# Multiple authorized folders share one global resource index.
# ==========================================

class DriveFolder(db.Model):
    __tablename__ = "drive_folders"

    id = db.Column(db.Integer, primary_key=True)
    folder_id = db.Column(db.String(255), unique=True, nullable=False, index=True)
    name = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    last_sync_at = db.Column(db.DateTime(timezone=True))
    last_sync_status = db.Column(db.String(40), default="Never", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)
