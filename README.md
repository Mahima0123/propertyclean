# PropertyTrust

PropertyTrust helps property data teams consolidate messy property records from multiple sources, identify inconsistencies and potential duplicates, and review records before exporting clean data.

**Live URL:** https://propertytrust-frontend.onrender.com  
**Track:** Track 3 — Messy Property Data  
**Video walkthrough:** https://drive.google.com/file/d/1bucGXOydF50oXkdzLYEnDpj9UIVj8xRf/view?usp=sharing

## The problem

Property data often comes from multiple sources with inconsistent formats, missing values, conflicting information, and unreliable record IDs. These problems make it difficult to determine whether records refer to the same property and whether the information can be trusted.

PropertyTrust addresses this by preserving original source data, normalizing incoming records, identifying data-quality issues and potential duplicates, and providing a human review workflow.

## What I built

The core workflow for a first-time user:

1. Open the deployed application.
2. Upload a property CSV file.
3. View the import summary and detected data-quality issues.
4. Review records flagged for missing values, suspicious values, or possible duplicates.
5. Open a review item and approve, reject, or edit the proposed data.
6. Export the processed batch as a CSV file.

The application preserves raw source values alongside normalized values so that the original information remains available for comparison and traceability.

## Key decisions

See [DECISION_LOG.md](DECISION_LOG.md) for the full decision log.

Three important decisions:

1. **Match by normalized address, city, and state:** Incoming source IDs are unreliable, so they are not used as the primary duplicate-matching key. ZIP-code differences alone do not prevent a potential match.
2. **Preserve raw and normalized data separately:** Original values remain available while standardized values support consistent processing and comparison.
3. **Use human review for uncertain records:** Potential duplicates, missing fields, and suspicious values are flagged rather than silently accepted or discarded.

## Architecture

- **Frontend:** Angular — provides the upload, summary, review, and export interface.
- **Backend:** Django and Django REST Framework — handles CSV ingestion, data processing, review actions, and API endpoints.
- **Data processing:** Python and pandas — parses and normalizes incoming CSV records.
- **Database:** PostgreSQL — stores import batches, source records, normalized data, issue flags, and review decisions.
- **Hosting:** Render — hosts the frontend and backend, with PostgreSQL for persistent storage.

**Architecture overview:**

```text
User
  |
  v
Angular Frontend (Render)
  |
  v
Django REST API (Render)
  |
  +---- pandas CSV processing
  |
  +---- normalization and issue detection
  |
  +---- duplicate grouping
  |
  v
PostgreSQL
  |
  v
Review workflow and CSV export
```

**Monthly hosting cost:** Not yet verified against the actual Render service plans and usage. The deployed application uses Render; check the Render billing dashboard before entering a monthly cost. Do not treat an estimated or free-tier amount as a confirmed cost.

## Running locally

### 1. Clone the repository

```bash
git clone https://github.com/Mahima0123/propertyclean.git
cd propertyclean
```

### 2. Set up the backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Configure these environment variables for the backend:

- `SECRET_KEY`
- `DEBUG`
- `DATABASE_URL`
- `FRONTEND_URL`

Run database migrations and start Django:

```bash
python manage.py migrate
python manage.py runserver
```

The backend runs at `http://127.0.0.1:8000` by default.

### 3. Set up the frontend

Open a second terminal from the project root:

```bash
cd frontend
npm install
npm start
```

Open the local Angular development URL printed in the terminal.

## Tests

Run the backend automated tests from the `backend` directory:

```bash
python manage.py test imports
```

**Latest result: 13 tests passed.**

The tests cover:

- Text and location normalization.
- Numeric and date parsing.
- Missing-field detection.
- CSV import and batch creation.
- Raw and normalized data preservation.
- Duplicate detection using normalized address, city, and state.
- Handling of unreliable incoming IDs.
- Creation of pending review items.
- Rejection of empty CSV files and files missing required columns.

Manual end-to-end checks also confirmed that uploaded batches persist after refresh, approved items leave the pending review queue, and edited values persist after refresh.

## AI usage

See [AI_LOG.md](AI_LOG.md) for the AI usage log.

**Exported AI interaction history:** [Add ChatGPT share link or exported history reference]

AI assistance was used for planning, implementation support, debugging, and documentation. Technical decisions, deployment, and application testing were reviewed and carried out as part of the project work.

## Known limitations

- Duplicate detection currently uses normalized address, city, and state. It does not implement fuzzy address matching.
- Potential duplicate groups are candidates for human review, not guaranteed matches.
- Conflicting values across sources are not automatically resolved.
- Property valuation and external property-data integrations are outside the current implementation.
- Authentication and role-based reviewer permissions are not included.
- Automated tests currently focus on backend import and normalization behavior; the full review and export API workflows do not yet have equivalent automated coverage.
- Testing has used synthetic challenge data. Production-scale performance and large concurrent imports have not been established.
- Hosting cost needs to be confirmed from the actual Render billing dashboard.