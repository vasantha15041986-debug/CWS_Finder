
# CWS Finder 2.0

A local wildlife resource-discovery prototype for authorized wildlife
archive metadata and approved programme information. CWS Finder helps
users discover media and source-backed facts while keeping original
Google Drive files in their original locations.

> **Important:** CWS Finder indexes metadata and links. It does not
> move, rename, modify, or delete original Google Drive files. Use only
> authorized sample or production folders.

## Project overview

Wildlife research and outreach teams often need to find photographs,
videos, and approved programme information across large archives. CWS
Finder provides a searchable interface over an authorized Google Drive
folder and a separate, human-reviewed fact inventory.

## Current capabilities

### Dashboard

-   Displays resource totals and image/video counts.
-   Displays the number of approved fact records.
-   Provides an overview of the resource-discovery workspace.

### Media Library and search

-   Paginated media search.
-   Keyword and metadata filters, including species, location,
    programme, activity, and resource type where those fields are
    available.
-   Displays indexed resource information and links to original Drive
    files.
-   Uses Drive-backed thumbnails where available, with a fallback when a
    thumbnail cannot be retrieved.

### Google Drive integration

-   Google OAuth connection for an authorized account.
-   Folder-based indexing and synchronization.
-   Stores stable Drive file IDs, metadata, and original links in the
    local index.
-   Uses metadata fingerprints to avoid duplicate records and skip
    unchanged records.
-   Synchronization does not move, rename, or delete original Drive
    files.

### Metadata administration and human review

-   Administrators can add or edit local index metadata.
-   Newly indexed media can enter a review queue.
-   Review Centre supports approval, requests for changes, and
    rejection.
-   Usage rights default to **Unknown** unless documentary evidence
    confirms permission.
-   Unknown rights must not be treated as permission for external use.
-   Filename-derived metadata is a suggestion only and must be checked
    by a human reviewer.

### Sourced Fact Search

-   Administrators can add a fact directly in the website without
    uploading it to Google Drive.
-   Each fact records a question, answer, source document name,
    publication date, and original source URL.
-   New and edited facts are sent for human review and remain
    unavailable to approved fact search until approved.
-   Approved Fact Search returns source-backed answers with source
    details and an original-source link.
-   When no matching approved fact is available, the system returns an
    explicit unknown response rather than guessing.
-   Fact Inventory provides an administrator view of pending, approved,
    and rejected fact records.
-   The dashboard reports the approved-fact count.

### Review workflow

-   Review tasks should be identified by record type (for example,
    media/metadata or fact).
-   Media approval updates the media record and its review/rights
    status.
-   Fact approval updates the fact record so it becomes available to
    approved fact search.
-   A request for changes should retain the record as pending and allow
    correction and resubmission.
-   Only approved facts should be searchable as verified facts.

## Technology

-   Python
-   Flask
-   SQLAlchemy
-   SQLite for local development
-   Google Drive API and Google OAuth
-   HTML, CSS, and JavaScript

## Project structure

The exact structure may vary by project revision. The main application
commonly includes:

``` text
CWS_Finder_2.0/
├── app.py
├── config.py
├── models.py
├── requirements.txt
├── seed_data.py
├── routes/
├── services/
├── templates/
├── static/
│   └── images/
├── instance/
└── README.md
```

The `instance/` directory may contain the local database and must not be
committed if it contains private or local data.

## Setup on Windows PowerShell

1.  Install Python 3.11 or later.
2.  Open the project folder in VS Code.
3.  Create and activate a virtual environment:

``` powershell
py -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

4.  Install dependencies:

``` powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

5.  Configure Google Drive OAuth:

    -   Create or use an authorized Google Cloud project.
    -   Enable the Google Drive API.
    -   Configure an OAuth client for a web application.
    -   Add `http://127.0.0.1:5000/oauth2callback` to the OAuth client's
        authorized redirect URIs.
    -   Place the OAuth client credentials file in the project root
        using the filename expected by the application.
    -   Configure the permitted Google Drive folder ID using the
        application's environment/configuration settings.
    -   Never commit OAuth credentials or access tokens.

6.  Configure environment variables as required by the local `config.py`
    and application setup. Keep secrets in a local `.env` file and do
    not commit it.

7.  Run the application:

``` powershell
python app.py
```

8.  Open `http://127.0.0.1:5000` in your browser. Visit Drive Indexing
    and connect the authorized Google account.

## Configuration and data

-   `DATABASE_URL` may be configured for the local SQLite database. The
    local database is commonly stored under Flask's `instance/`
    directory.
-   `GOOGLE_DRIVE_FOLDER_ID` (or the configuration name used by the
    installed revision) should identify the permitted root folder.
-   OAuth client credentials, access tokens, `.env` files, local
    databases, and virtual environments must never be committed to Git.
-   Back up the project folder and local database before replacing
    application files or applying updates.

## Safety and data rules

-   Use only authorized sample or production folders.
-   Original Drive files are not copied, moved, renamed, or deleted by
    metadata indexing.
-   Google Drive access does not itself grant permission for external
    use.
-   Usage rights remain **Unknown** unless documentary evidence confirms
    permission.
-   Metadata inferred from filenames or folders is not proof of species,
    location, photographer, programme, or activity.
-   Human review is required for uncertain metadata, rights, and fact
    records.
-   Fact Search must return only approved, source-backed facts.
-   If no approved source supports a question, the application must say
    it does not know rather than inventing an answer.

## Testing checklist

Before a demonstration or submission, verify:

1.  Google Drive connects and synchronization completes.
2.  Newly added sample material is indexed and can be found through
    Media Library search.
3.  Original Drive links open the correct files.
4.  Usage rights are visible and unknown rights do not permit external
    use.
5.  Metadata review can approve, request changes, and reject records.
6.  A directly entered fact is saved as pending and appears in Fact
    Inventory.
7.  An approved fact appears in Fact Search with its source name, date,
    and original link.
8.  Pending and rejected facts do not appear in approved search.
9.  An unsupported question returns an explicit unknown response.
10. Dashboard approved-fact totals match the approved fact inventory.

Record actual test results and screenshots separately; do not claim a
test passed unless it has been performed.

## Prototype limitations and deployment notes

-   The current synchronization approach is intended for a local
    prototype and may use a background thread and paginated folder scan.
-   For a production archive with very large numbers of files or
    concurrent users, use a durable job queue, persistent
    synchronization cursors or change notifications, monitoring/retries,
    and a production database such as PostgreSQL.
-   Do not run multiple Flask development-server workers if the
    synchronization worker is process-local.
-   Review the current code and configuration before deploying; this
    README describes the intended workflow and must be kept aligned with
    the installed revision.

## Branding and thumbnails

-   Place the authorized Centre for Wildlife Studies logo at the asset
    path expected by the application (for example,
    `static/images/cws-logo.png`).
-   The interface may use a text fallback until the approved logo asset
    is supplied.
-   Media thumbnails are retrieved through the application's server-side
    Drive integration where available. Files without an accessible
    thumbnail should show a clear fallback rather than a broken image.

## Fact workflow update

- Administrators can add a fact directly from **Fact Search** without uploading it to Google Drive.
- Every new fact is saved as **Pending Review** and creates a Review Centre task.
- Review Centre fact cards include **Edit fact**, **Needs changes**, **Approve**, and **Reject** actions.
- Saving an edited fact returns it to pending review; it is not searchable until approved.
- Approved facts appear in Fact Search with their source document, publication date, and original URL.
- The Dashboard includes an **Approved Facts** count.

### Applying this update to an existing installation

1. Stop the running Flask server (`Ctrl+C`).
2. Make a backup copy of your existing `instance/cws_finder.db` and `.env` file.
3. Extract this update over your existing `CWS_Finder_2.0` folder and choose **Replace** for the updated application files.
4. Do not delete or replace your existing `.env`, `client_secret.json`, `token.json`, `instance/cws_finder.db`, or virtual environment.
5. Start the app again using `python app.py`.
6. Sign in as an administrator. Open **Fact Search** to add a fact, then open **Review Centre** to edit, request changes, approve, or reject it.

New facts require a question, answer, source document name, publication date, and original HTTP(S) source URL. They remain unavailable to search until approved by an administrator.
