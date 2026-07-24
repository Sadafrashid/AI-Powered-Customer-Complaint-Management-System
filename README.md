# AIVOA — AI-Powered Customer Complaint Management System
### Pharmaceutical Manufacturing (API & FDF) — QMS Customer Complaint Module

An AI-copilot-driven Customer Complaint Management module: instead of manually filling out the
complaint form, a user talks to **AIVOA Copilot** (chat, or by uploading a complaint email/PDF),
and the AI extracts structured fields, populates the **Log Customer Complaint** form, and reasons
through an **AI Risk Assessment** (severity, next action, root cause, CAPA, regulatory
reportability, duplicate detection).

---

## 1. Why this design (a quick QMS primer)

In a pharmaceutical QMS (ICH Q10 / WHO GMP / 21 CFR Part 211 style processes), the **Customer
Complaint** module is the intake point for any external-facing quality signal — a distributor
reporting discolored capsules, a hospital reporting an efficacy issue, a bulk-drug buyer reporting
an out-of-specification API shipment. Its job is to:

1. **Capture** the complaint accurately (product, batch, quantity, description) — because
   traceability back to a specific batch/lot is what lets QA pull batch manufacturing records,
   retained samples, and stability data.
2. **Triage / risk-assess** it quickly — severity classification drives SLAs (a critical/patient
   safety issue must be escalated same-day; a minor packaging issue can go into a trend log).
3. **Route** it to the right owner (QA investigation, Pharmacovigilance, Regulatory Affairs).
4. **Feed CAPA** (Corrective and Preventive Action) and trend analysis, and — where applicable —
   regulatory reporting obligations (e.g., adverse event reporting timelines).

This app automates steps 1–3 with an LLM agent so a QA/customer-service user can log a complaint in
one natural-language sentence instead of hunting through a 20-field form.

---

## 2. Architecture

```
┌────────────────────────┐        ┌──────────────────────────────────────────┐
│   React + Redux (UI)   │  REST  │              FastAPI backend              │
│  ┌──────────┐┌───────┐ │ <────> │  ┌────────────┐   ┌────────────────────┐ │
│  │ Complaint││Copilot│ │        │  │ /complaints│   │ /copilot/chat       │ │
│  │   Form   ││ Chat  │ │        │  │ /documents │   │ /documents/extract  │ │
│  └──────────┘└───────┘ │        │  └─────┬──────┘   └──────────┬─────────┘ │
└────────────────────────┘        │        │                     │           │
                                   │        v                     v           │
                                   │   Postgres/MySQL       LangGraph Agent    │
                                   │   (complaints,         (extract → assess │
                                   │    chat_messages)       risk → dedupe →  │
                                   │                          reply)          │
                                   └───────────────┬────────────────────────┘
                                                    v
                                          Groq LLM API
                                   (gemma2-9b-it, llama-3.3-70b-versatile)
```

### LangGraph workflow (`backend/app/agent/graph.py`)
Every AI interaction — Tool 1 (Log Complaint), Tool 2 (Edit Complaint), and Tool 3 (Document
Extraction) — runs through **one shared graph** with 4 nodes:

1. **`extract`** — Groq `gemma2-9b-it` reads the chat message (or extracted document text) plus
   the *existing* complaint record, and returns only the fields that are new/changed. This is what
   makes "ah sorry, the batch number is BMX240602" correctly update just that one field without
   wiping out everything else already captured.
2. **`assess_risk`** — Groq `llama-3.3-70b-versatile` (stronger reasoning model) looks at the full
   current record and produces the AI Copilot Risk Assessment: severity, priority, risk score,
   next action/routing, regulatory reportability, rationale, root-cause hypothesis, CAPA
   recommendation, and a completeness check.
3. **`check_duplicates`** — a DB lookup (bonus feature) flags other complaints against the same
   product + batch number, a common recurring-defect signal.
4. **`reply`** — Groq `gemma2-9b-it` drafts a short natural-language confirmation back to the user.

### Why two models?
The assignment mandates `gemma2-9b-it` as the primary model. It's fast/cheap and works well for
straightforward field extraction and short replies. For the risk-assessment reasoning step (and as
a fallback if JSON parsing fails on document extraction), we escalate to
`llama-3.3-70b-versatile` for better structured reasoning — exactly the kind of model-routing
decision a real QMS copilot would make.

---

## 3. Mandatory features implemented

| # | Feature | Where |
|---|---------|-------|
| 1 | **Log Complaint tool** — free text → structured form + risk assessment | `POST /api/copilot/chat` |
| 2 | **Edit Complaint tool** — natural-language corrections, preserves other fields | same endpoint, `extract` node diffs against existing record |
| 3 | **Document Extraction tool** — upload PDF/email → extract + populate + risk-assess, then still editable via chat | `POST /api/documents/extract` + sample PDF in `backend/sample_data/sample_complaint_email.pdf` |

## 4. Bonus features implemented

- **AI Risk Classification** (severity/priority/risk score) — `assess_risk` node
- **Root Cause Recommendation** — `root_cause_suggestion` field
- **CAPA Recommendation** — `capa_recommendation` field
- **Complaint Completeness Checker** — `completeness_status` field (flags missing batch #, qty, etc.)
- **Complaint Summary** — `ai_summary` field (QA-dashboard-ready one-liner)
- **Duplicate Complaint Detection** — `check_duplicates` node (product + batch match against DB)

---

## 5. Setup

### Backend

```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# then edit .env:
#   GROQ_API_KEY=<create a new key at https://console.groq.com/keys>
#   DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/pharma_complaints   (default, matches the assignment's required stack)
#   or  mysql+pymysql://user:pass@localhost:3306/pharma_complaints   (comment out psycopg2-binary in requirements.txt, uncomment pymysql)

uvicorn app.main:app --reload --port 8000
```

Tables are auto-created on startup via `Base.metadata.create_all` (fine for this demo; swap in
Alembic migrations for production).

> **Note on database choice:** the assignment specifies MySQL/PostgreSQL, so that's the default
> here. `.env.example` also documents a commented-out `sqlite:///./pharma_complaints.db` URL,
> useful only for a quick local trial without installing a DB server — swap back to
> Postgres/MySQL before submitting/demoing if you use it.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173`. Vite proxies `/api/*` to `http://localhost:8000`.

### Tests

```bash
cd backend
pytest -q
```

Covers `app/agent/tools.py`: correction-vs-new-complaint field extraction (Groq calls mocked, so
no API key needed to run these) and duplicate-detection query logic, using an in-memory SQLite DB
scoped to the test session only.

---

## 6. Demo script (matches the assignment workflow)

1. **Log Complaint tool**: In the AIVOA Copilot chat, type:
   > Apollo Pharmacy reported discolored capsules in Amoxicillin Capsules 500 mg.

   The left form populates (product name, strength, complaint category, description), and the
   Risk Assessment panel fills in with severity/next action/etc. Fields the AI just set are
   highlighted with an **AI** tag.

2. **Edit Complaint tool**: Follow up with:
   > ah sorry the batch number is BMX240602 and affected quantity is 48 capsules

   Only `batch_number` and `affected_quantity` update; everything else (product, severity,
   description) stays intact, and the risk assessment re-runs against the fuller record.

3. **Document Extraction tool**: Click **"Upload complaint email / PDF"** and select
   `backend/sample_data/sample_complaint_email.pdf` (a realistic complaint letter about a
   Metformin Hydrochloride API shipment, batch `MFH260712A`). The form and risk panel populate
   from the document.

4. Then continue correcting via chat:
   > ah sorry the batch number is CHG260712A and affected quantity is 50 kg (2 HDPE Drum)

   The form updates those two fields only, on top of the document-extracted data.

5. Click **Submit Complaint** to move status from `Draft` → `Submitted`.

---

## 7. Notes / scope

- Built for demonstration, not production hardening: no auth/RBAC, no Alembic migrations, and
  `check_duplicates` uses a simple exact-match heuristic rather than embeddings/vector search.
- OCR is not implemented — the sample PDF is text-based (as permitted by the assignment: "Production
  grade OCR or document parsing is not required"). For scanned/image PDFs, swap in
  `pytesseract` + `pdf2image` in `backend/app/utils/pdf_extract.py`.
- The `PATCH /api/complaints/{id}` endpoint allows manual field edits directly in the UI as well —
  included for QA reviewers finalizing a record, but the assignment's core workflow (do not fill
  the form by hand) is achieved entirely through the three AI tools above.
