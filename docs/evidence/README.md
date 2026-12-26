# CWS Finder 2.0 – Fact Search Verification Evidence

This folder contains screenshots demonstrating the sourced fact-search workflow.

## 1. Supported query

The screenshot below shows a supported question about tiger conservation. The answer displays its source document, publication date and original source link.

Original source: https://cwsindia.org/saving-tigers-starts-with-people-poaching-prey-and-paychecks/

## 2. Unsupported query

The screenshot below shows an unsupported question. The system correctly responds with "I do not know" because no matching approved source-backed fact is available.

![Unsupported query result](unsupported_query.png)

## 3. Approved fact inventory

![Approved fact inventory](approved_fact_inventory.png)

## 4. Approved fact filtering

The application only returns facts with approved status and the required source information.

![Approved fact filtering code](approved_filter_code.png)

## 5. Unknown response handling

The application returns an explicit "I do not know" response when no matching approved fact is found.

![Unknown response code](unknown_response_code.png)

## Verification result

The automated test suite completed successfully:

- 5 tests passed.
- Supported fact returns source evidence.
- Unsupported questions return "I do not know".
- Pending facts are not searchable.
- Media search pagination works.
- Health endpoint works.

The screenshots and automated tests provide evidence of the fact-search verification workflow.

### 6. Actual fact-search results

**Supported query**

Question: What factors affecting tiger conservation are discussed in the article?

Returned answer: Tiger conservation is influenced by poaching, prey availability, and the livelihoods of local communities.

Source document: Saving Tigers Starts With People: Poaching, Prey, and Paychecks

Publication date: 2026-11-20

Original source: https://cwsindia.org/saving-tigers-starts-with-people-poaching-prey-and-paychecks/

**Unsupported query**

Question: What is the current tiger population in Antarctica?

Returned response: "I do not know. No matching approved source-backed fact was found."

The application does not invent answers when approved evidence is unavailable.
## 6. Actual API verification results

### Supported query

Question: What factors affecting tiger conservation are discussed in the article?

Returned answer: Tiger conservation is influenced by poaching, prey availability, and the livelihoods of local communities.

Source document: Saving Tigers Starts With People: Poaching, Prey, and Paychecks

Publication date: 2026-11-20

Original source URL: https://cwsindia.org/saving-tigers-starts-with-people-poaching-prey-and-paychecks/

The API response is verified by automated test assertions for the answer, source document, source date and source URL.

### Unsupported query

Question: What is the current tiger population in Antarctica?

Returned response: I do not know. No matching approved source-backed fact was found.

The automated test verifies that the response starts with "I do not know" and that the results list is empty.

### Automated verification

Command executed:

`python -m pytest`

Result: **5 passed**

The tests verify health, media search pagination, unsupported-question handling, pending-fact filtering, and source evidence for approved facts.
## 6. API response evidence

### Supported API response
The screenshot shows the actual API response containing:
- Returned answer
- Source document
- Publication date
- Original source URL
- Approved status

![Supported API response](supported_api_response.png)

### Unsupported API response
The screenshot shows the actual API response:
"I do not know. No matching approved, source-backed fact was found."

![Unsupported API response](unsupported_api_response.png)

## complete overview

# CWS Finder 2.0 – Evidence and Verification

This folder contains screenshots documenting the CWS Finder 2.0 application, its Google Drive connection and indexing workflow, the addition and discovery of new material, and sourced Fact Search verification.

## 1. Application overview

- `01_dashboard.png` – application dashboard.
- `02_media_search.png` – wildlife media search interface and results.
- `03_fact_search.png` – Fact Search interface.
- `05_drive_index.png` – Google Drive indexing page.
- `06_review_centre.png` – Review Centre interface.

## 2. Google Drive connection and folder setup

- `07_drive_connection.png` – Drive connection interface.
- `09_connected_folder.png` – connected Google Drive folder configuration.

The screenshots document the configured Drive connection and the folder selected for indexing. Sensitive credentials and tokens are not included.

## 3. Synchronization and indexing

- `10_sync_started.png` – synchronization initiation.
- `11_sync_completed.png` – completed synchronization status.
- `successful_sync_after_adding.png` – synchronization result after adding the new sample materials.

The synchronization screenshots show the application performing its refresh and reporting the resulting indexing status.

## 4. Demonstration of adding new material

- `13_original_drive_before_addingfiles.png` – original Drive folder before the new material was added.
- `13_original_drive_files.png` – original Drive folder contents.
- `original_drive_files.png` – Drive folder view of the source files.
- `14_new_materials.png` – newly added sample material.
- `15_new_material_search.png` – search results for the new material.
- `16_new_material_search_in_media.png` – the new material displayed in the Media Search interface.
- `17_original_source_link.png` – opened resource/source view showing the original source link or location.
- `access_permissions.png` – Google Drive sharing/access dialog showing the existing access configuration.

Together, these screenshots document the before/after Drive folder state, the new material, its discovery in CWS Finder, and the source/access information. The original files remain in the Google Drive folder; the workflow indexes and links to them rather than requiring them to be moved into the application.

## 5. Fact Search: supported and unsupported questions

- `supported_query.png` – supported question and returned source-backed answer.
- `supported_api_response.png` – API response containing the answer and source metadata.
- `unsupported_query.png` – unsupported question with the explicit “I do not know” response.
- `unsupported_api_response.png` – API response for the unsupported question.
- `approved_fact_inventory.png` – approved fact inventory with source and publication-date information.
- `approved_filter_code.png` – automated test output and approved-fact filtering evidence.
- `unknown_response_code.png` – implementation evidence for unknown-response handling.

For the supported example, the application returns information about factors affecting tiger conservation, with the source document, publication date and original URL:

- Source document: *Saving Tigers Starts With People: Poaching, Prey, and Paychecks*
- Publication date: 2026-11-20
- Original source: https://cwsindia.org/saving-tigers-starts-with-people-poaching-prey-and-paychecks/

For the unsupported example, the question asks for the current tiger population in Antarctica. The application returns: “I do not know. No matching approved, source-backed fact was found.”

## 6. Automated verification

The automated test suite was run with:

```bash
python -m pytest
```

Recorded result: **5 passed**. The tests cover the health endpoint, media-search pagination, non-invention of answers, exclusion of pending facts from search, and source evidence for approved facts. See `approved_filter_code.png` for the terminal output.

## Evidence note

These screenshots are demonstrations of the application and its workflow. They do not replace a live review of the connected Drive folder or its access settings. Existing Drive permissions should remain unchanged during the demonstration.
