"""Read-only Google Drive metadata integration. Original files are never moved or copied."""
import os
from pathlib import Path
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


def oauth_flow(config):
    client_file = Path(config["GOOGLE_CLIENT_SECRETS_FILE"])
    if not client_file.exists():
        raise FileNotFoundError(
            f"Google OAuth client file not found: {client_file}. Add your authorized client_secret.json."
        )
    flow = Flow.from_client_secrets_file(
        str(client_file),
        scopes=SCOPES,
        autogenerate_code_verifier=True
    )
    flow.redirect_uri = config["GOOGLE_REDIRECT_URI"]
    return flow


def load_credentials(config):
    token_file = Path(config["GOOGLE_TOKEN_FILE"])
    if not token_file.exists():
        return None
    creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_file.parent.mkdir(parents=True, exist_ok=True)
        token_file.write_text(creds.to_json(), encoding="utf-8")
    return creds if creds and creds.valid else None


def drive_client(config):
    creds = load_credentials(config)
    if not creds:
        raise RuntimeError("Google Drive is not connected. Authorize Google Drive first.")
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def classify_mime(mime_type):
    if mime_type.startswith("image/"):
        return "image"
    if mime_type.startswith("video/"):
        return "video"
    if mime_type.startswith("audio/"):
        return "audio"
    if mime_type in ("application/pdf", "application/msword") or "document" in mime_type or "spreadsheet" in mime_type or "presentation" in mime_type:
        return "document"
    return "other"


def list_drive_files(service, folder_id, page_token=None, page_size=1000):
    """One bounded page. Caller persists it before requesting the next page."""
    query = "trashed = false"
    if folder_id:
        query += f" and '{folder_id}' in parents"
    return service.files().list(
        q=query,
        pageSize=min(max(int(page_size), 1), 1000),
        pageToken=page_token,
        fields="nextPageToken, files(id,name,mimeType,webViewLink,parents,modifiedTime,size,md5Checksum,description,trashed)",
        orderBy="folder,name",
        supportsAllDrives=True,
        includeItemsFromAllDrives=True
    ).execute()


def get_drive_folder(service, folder_id):
    """Validate folder access and return its name without downloading content."""
    return service.files().get(
        fileId=folder_id,
        fields="id,name,mimeType,trashed",
        supportsAllDrives=True
    ).execute()
