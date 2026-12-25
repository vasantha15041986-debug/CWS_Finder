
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
