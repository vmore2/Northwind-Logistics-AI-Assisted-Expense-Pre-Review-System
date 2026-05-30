# Northwind Logistics — AI-Assisted Expense Pre-Review System

An intelligent expense pre-review system that uses GPT-4o to extract receipt data, check compliance against a 30-page corporate policy library, and present cited verdicts to human reviewers.

```mermaid
graph TD
    User([User in Browser]) -->|Uploads Receipt / Asks Q&A| FE[Next.js Frontend]
    FE -->|API Requests| BE[FastAPI Backend]
    
    subgraph FastAPI Backend
        BE -->|1. Parse files & render PDFs| Parse[PyMuPDF Page Renderer]
        Parse -->|2. Vision Extraction| LLM_Vision[GPT-4o Vision]
        LLM_Vision -->|3. Extracted JSON Schema| RAG[RAG Query Generator]
        RAG -->|4. Search policy chunks| Vector[ChromaDB Vector Store]
        Vector -->|5. Retrieval Context| LLM_Review[GPT-4o Policy Critic]
        LLM_Review -->|6. Schema-constrained Verdict| DB[(SQLite Database)]
        DB -->|7. Persisted State| BE
    end
    
    BE -->|JSON Response| FE
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **OpenAI API key** (GPT-4o access required)

### 1. Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Configure API key
cp .env.example .env
# Edit .env and set your OPENAI_API_KEY

# Start the server
uvicorn app.main:app --reload --port 8000
```

On first startup, the server will:
- ✅ Create the SQLite database
- ✅ Seed 5 sample employees
- ✅ Ingest all policy PDFs into the ChromaDB vector store

### 2. Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) to access the application.

---

## 📐 Architecture

```
┌────────────────────┐     ┌─────────────────────────┐
│   Next.js Frontend │────▶│   FastAPI Backend        │
│   (React, TypeScript)    │                           │
│   Port 3000        │     │   Port 8000              │
└────────────────────┘     │                           │
                           │  ┌─────────────────────┐ │
                           │  │ Receipt Extraction   │ │
                           │  │ GPT-4o Vision        │ │
                           │  └──────────┬──────────┘ │
                           │             │             │
                           │  ┌──────────▼──────────┐ │
                           │  │ Policy RAG Engine    │ │
                           │  │ ChromaDB + GPT-4o    │ │
                           │  └──────────┬──────────┘ │
                           │             │             │
                           │  ┌──────────▼──────────┐ │
                           │  │ SQLite Database      │ │
                           │  │ Persistent State     │ │
                           │  └─────────────────────┘ │
                           └───────────────────────────┘
```

### Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| **GPT-4o Vision for ALL receipt formats** | Unified pipeline: PDFs are rendered to images via PyMuPDF, so text PDFs, scanned PDFs, photos, and screenshots all go through the same model. No fragile OCR fallbacks. |
| **Schema-constrained LLM outputs** | Every LLM call uses OpenAI's `json_schema` response format with Pydantic models. Zero free-text parsing. This eliminates an entire class of reliability bugs. |
| **ChromaDB for policy retrieval** | Lightweight, embedded, Python-native. No external service or Docker dependency required. Persistent across restarts. |
| **SQLite via SQLAlchemy** | Zero-config persistence that survives restarts. Portable. Sufficient for the assignment's scale. Would swap to PostgreSQL for production. |
| **Multi-query RAG retrieval** | For each receipt, we generate 2-4 retrieval queries (category-specific + general receipt requirements). This dramatically improves recall vs. single-query RAG. |
| **Separate alcohol detection** | Alcohol is detected both during receipt extraction AND during policy checking. Belt-and-suspenders approach prevents misses on this high-risk violation. |
| **City tier lookup** | Tier 1/2/3 cities are hardcoded from TEP-004 §3 to determine lodging and meal caps. The LLM cross-references these during verdict generation. |

### Tradeoffs

| Tradeoff | Discussion |
|----------|------------|
| **Cost per receipt ($0.08-$0.15)** | Using GPT-4o Vision is more expensive than a local OCR model, but dramatically more accurate across receipt formats. At Northwind's scale (~300 submissions/month), this is ~$45-$135/month vs. engineering a custom OCR pipeline. |
| **Latency (~3-8s per receipt)** | Sequential extraction → verdict pipeline. Could parallelize extraction across multiple receipts, but kept simple for clarity. |
| **No fine-tuned model** | We use prompting + RAG rather than fine-tuning. This is intentional: policy updates are frequent, and re-chunking + re-embedding is instant vs. re-training. |
| **SQLite vs. PostgreSQL** | SQLite is sufficient for demo/assignment scale. Production would use PostgreSQL with connection pooling. The SQLAlchemy ORM makes this a config change. |
| **No authentication** | Intentionally omitted for the assignment. Production would add OAuth2/SSO with role-based access (submitter, reviewer, admin). |

---

## 📊 Evaluation Harness

```bash
cd eval

# Run against the 5 sample submissions
python run_eval.py --expected expected_outcomes.json --api-url http://localhost:8000
```

### Metrics Measured

| Metric | What it measures | Why it matters |
|--------|-----------------|---------------|
| **Verdict Accuracy** | % of line items with correct verdict | Core correctness |
| **Category Accuracy** | % of line items correctly categorized | Upstream accuracy |
| **Citation Faithfulness** | % of citations with real policy text | Trust & auditability |
| **Refusal Rate** | % of out-of-scope Q&A correctly refused | Hallucination prevention |
| **False Positive Rate** | % of clean items incorrectly flagged | User experience |
| **False Negative Rate** | % of violations missed | Risk exposure |

### Expected Outcomes

| Submission | Employee | Expected |
|-----------|----------|----------|
| 01 | Sarah Chen (Denver) | ✅ All compliant — within all caps |
| 02 | Marcus Rivera (Boston conf) | ✅ All compliant — conference rates, Premium Select OK for 6h+ |
| 03 | Priya Patel (Chicago) | ⚠️ Alinea dinner $148 exceeds $75 Tier 2 cap |
| 04 | James Walker (Austin) | ⚠️ $26 alcohol at Franklin BBQ on solo travel |
| 05 | Linda Foster (Seattle) | ⚠️ Hyatt $389/nt exceeds $350 Tier 1 cap, booked outside Concur |

---

## 💰 Cost Analysis

### Per-Submission Cost (GPT-4o)

| Component | Tokens (est.) | Cost |
|-----------|--------------|------|
| Receipt extraction (vision) | ~2,000 input + 500 output | ~$0.03 per receipt |
| Policy retrieval embedding | ~200 tokens | ~$0.00002 |
| Verdict generation | ~4,000 input + 800 output | ~$0.05 per verdict |
| **Total per receipt** | | **~$0.08-0.12** |

### At Northwind Scale (~300 submissions/month, ~8 receipts each)

| | Monthly | Annual |
|--|---------|--------|
| **Receipts processed** | 2,400 | 28,800 |
| **API cost** | $192 - $288 | $2,304 - $3,456 |
| **Infrastructure** | ~$20 (Railway/Render) | ~$240 |
| **Total** | **~$212 - $308** | **~$2,544 - $3,696** |

### Scaling to 10,000 submissions/day

At 80,000 receipts/day:
- **API cost**: ~$8,000/day → would need to batch, cache, and potentially use a fine-tuned smaller model for extraction
- **Mitigations**: Cache policy embeddings, batch receipt extraction, use GPT-4o-mini for initial triage (route only ambiguous cases to GPT-4o)
- **Estimated reduced cost**: $2,000-3,000/day with tiered model strategy

---

## 🛣️ What's Next

1. **Authentication & RBAC** — OAuth2/SSO with roles (submitter, reviewer, admin, VP approver)
2. **Receipt image storage** — S3/GCS for original receipt files with signed URLs
3. **Approval workflows** — Route flagged items to the correct approver (VP for alcohol, department head for over-cap)
4. **Batch processing** — Parallel receipt extraction with async workers (Celery/Redis)
5. **Model evaluation framework** — A/B test different models, measure accuracy drift over time
6. **Policy version control** — Track policy changes, re-evaluate historical submissions against new policies
7. **Feedback loop** — Use override data to improve verdict accuracy (few-shot examples from corrections)
8. **Mobile receipt capture** — Camera upload with auto-crop and orientation correction

---

## 📁 Project Structure

```
├── backend/                    # FastAPI Python backend
│   ├── app/
│   │   ├── main.py            # App entry point + lifespan
│   │   ├── config.py          # Environment configuration
│   │   ├── database.py        # SQLAlchemy setup
│   │   ├── models.py          # ORM models
│   │   ├── schemas.py         # Pydantic schemas (API + LLM)
│   │   ├── routers/           # API endpoints
│   │   ├── services/          # Business logic
│   │   └── ingestion/         # Policy & seed data loading
│   ├── data/                  # SQLite DB + ChromaDB (gitignored)
│   └── requirements.txt
├── frontend/                   # Next.js TypeScript frontend
│   └── src/
│       ├── app/               # Pages (App Router)
│       ├── components/        # React components
│       └── lib/               # API client + types
├── eval/                       # Evaluation harness
│   ├── run_eval.py            # CLI evaluation runner
│   └── expected_outcomes.json # Ground truth
├── policies/                   # Policy PDFs (provided)
├── submissions/                # Sample submissions (provided)
└── README.md                  # This file
```

---

## 📄 License

This project was built as a take-home assignment for Northwind Logistics.
