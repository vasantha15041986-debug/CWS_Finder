# CWS Finder 2.0

A local resource-discovery prototype for authorized wildlife archive metadata. It does not move, rename, download, or modify original Google Drive files.

## Current capabilities

- Dashboard statistics and paginated media search.
- Search filters for keyword, species, location, programme, activity and resource type.
- Google Drive OAuth using the read-only `drive.metadata.readonly` scope.
- Folder-tree metadata indexing in bounded Drive API pages, storing file IDs, metadata and original links only.
- Stable Drive file IDs and metadata fingerprints to avoid duplicate records and skip unchanged records.
- Rights default to `Unknown`; Drive access is not external-use permission.
- Fact search returns only approved records with source document and source link; otherwise it says `I do not know`.
- Review queue for newly indexed media and review endpoints for metadata/fact decisions.

## Important deployment note

The included threaded sync worker is suitable for a single-user local prototype. For a production archive containing hundreds of thousands of files and concurrent users, deploy PostgreSQL and move synchronization to a durable worker queue (for example Celery/RQ with Redis), add monitoring/retries and use the Google Drive Changes API for efficient incremental change feeds. Do not run multiple Flask development-server workers with the in-process thread worker.

## Setup on Windows PowerShell

1. Install Python 3.11+.
2. Open this folder in VS Code.
3. Create and activate a virtual environment:

   ```powershell
   py -m venv venv
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\venv\Scripts\Activate.ps1
   ```

4. Install packages:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

5. Copy `.env.example` to `.env`. Set a long random `SECRET_KEY`, and set `GOOGLE_DRIVE_FOLDER_ID` to a folder you are authorized to index.
6. In Google Cloud Console, enable Google Drive API and create an OAuth Desktop/Web client as appropriate for the redirect URI `http://127.0.0.1:5000/oauth2callback`. Save its downloaded client file as `client_secret.json` in the project root. Add `http://127.0.0.1:5000/oauth2callback` to the OAuth client's authorized redirect URIs if using a Web application client.
7. Run:

   ```powershell
   python app.py
   ```

8. Open `http://127.0.0.1:5000`, then visit Drive Indexing and connect the authorized Google account.

## Configuration

- `DATABASE_URL=sqlite:///cws_finder.db` uses Flask's instance directory for the local SQLite database.
- For production use PostgreSQL, for example `postgresql+psycopg://USER:PASSWORD@HOST:5432/cws_finder` and install `psycopg[binary]`.
- `GOOGLE_DRIVE_FOLDER_ID` must identify the permitted root folder.
- `client_secret.json`, `token.json`, `.env`, local databases and virtual environments must never be committed to Git.

## Safety and data rules

- Index metadata and links; do not copy originals into the app.
- Use only authorized sample or production folders.
- `usage_rights` stays `Unknown` unless documentary evidence confirms permission.
- Metadata inferred from names/folders is not proof of species, location, photographer or activity. Human review is required.
- Only approved, source-backed fact records are returned by the fact-search API. No match means `I do not know`.
- Human approval is required before external use.

## Seed sample records

The four clearly marked simulated records can be inserted with:

```powershell
python seed_data.py
```

They are test data, not CWS archive records.

## API endpoints

- `GET /health`
- `GET /api/dashboard-stats`
- `GET /api/media/search`
- `GET /api/facts/search?q=...`
- `GET /api/review`
- `POST /api/review/<task_id>/complete`
- `GET /api/drive/status`
- `GET /api/drive/connect`
- `POST /api/drive/sync`
- `GET /api/drive/sync-status`

## Known implementation boundary

This version includes initial folder-tree pagination and fingerprint-based unchanged-file detection. It currently enumerates the authorized folder tree on each manual sync; it is not yet a durable production-scale incremental Changes API pipeline. The included in-process worker is not a substitute for a production task queue. Validate load, quotas, failure recovery and permissions against an authorized test folder before connecting a large live archive.


## Multiple Google Drive folders and duplicate prevention

- Open **Drive Indexing** and connect Google Drive once.
- Paste a folder ID from a Google Drive folder URL into **Connected folders** and choose **Add folder**. The app validates that the authorized account can read the folder and that it is a folder.
- Add additional folders the same way. Active folders are synchronized together, including nested folders. A folder can be paused and re-enabled without deleting its indexed records.
- The database uses the Google Drive file ID as a global unique key, so the same Drive file found through more than one connected folder is indexed only once.
- For separate uploads with the same MD5 checksum, the index maps the duplicate snapshot without creating a second resource and creates a human-review task. A matching checksum is a duplicate candidate, not proof that the two files should be deleted.
- Original Drive files are never downloaded, moved, renamed or deleted by this metadata sync.

**Database note:** the folder manager adds a new `drive_folders` table. Existing tables and the existing SQLite database are not dropped. Back up the project folder before replacing application files.

**Current prototype limitation:** synchronization still runs in a local background thread and performs a paginated folder-tree scan. For a production archive with hundreds of thousands of files, move the worker to a durable job queue and use the Drive Changes API with persistent cursors and PostgreSQL.


## Branding asset
Place the official Centre for Wildlife Studies logo at `static/images/cws-logo.png`. The interface currently uses a temporary CWS text fallback until the official logo is supplied.

## Wildlife thumbnails
The media gallery requests Google Drive thumbnail images through `/api/media/<resource_id>/thumbnail`. The server uses the locally stored OAuth credentials and does not expose access tokens to the browser. Files without a Drive thumbnail show a clear fallback instead of a broken image.

# CWS_Finder

