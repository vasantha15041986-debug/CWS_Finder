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