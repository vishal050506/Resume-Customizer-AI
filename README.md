# Resume Customizer AI

An AI-powered full-stack web application that analyzes a candidate's **PDF or DOCX resume** against a target **Job Description (JD)** and generates an ATS-friendly tailored resume, match & ATS scores, keyword gap suggestions, a diff comparison view, and a custom cover letter — with real-time streaming, inline editing, PDF/DOCX/TXT exports, and optional user accounts for saving history.

---

## Features

### Core Features
- **Job Description Input:** Paste any role description with live character count and validation (`50–25,000` chars), plus a one-click sample JD loader.
- **Resume Upload & Parsing:** Drag-and-drop or browse `.pdf` and `.docx` files (up to 5 MB), displaying filename and size. Extracts text via `PyMuPDF` and `python-docx` (including Word tables), with **multimodal AI fallback** for scanned/image-only PDFs and automatic rejection of non-resume documents.
- **AI Resume Customization:**
  - Rewrites the **Summary** to align with the target role and experience level.
  - Prioritizes and categorizes **Technical Skills** (`skill_categories`) matching the JD.
  - Refreshes and reorders **Experience** & **Projects** bullets using JD-aligned action verbs while remaining truthful to the original resume.
  - Lists **Suggested Missing Keywords** without fabricating unverified skills.
- **ATS-Friendly Preview & Multi-Format Export:** Clean single-column resume layout with clickable contact links (`Email`, `Mobile`, `Portfolio`, `GitHub`, `LinkedIn`) and one-click downloads as **PDF**, **DOCX**, or **TXT**.
- **Error Handling:** Clear, structured error messages for invalid file types (`415`), oversized files (`413`), empty/non-resume documents (`422`), rate limits (`429`), timeouts (`504`), and upstream AI errors (`502`/`503`).

### Bonus Features
- **Match Score & ATS Readiness Score:** `0–100%` gauges comparing baseline JD alignment and tailored ATS readiness.
- **Clickable Missing Keywords:** Click any `+ Keyword` chip under *Suggested Missing Keywords* to add genuine skills directly into your tailored resume and exports.
- **Diff View:** Unified (`+`/`-`) and Side-by-Side line comparison between original extracted text and tailored output.
- **Multiple Resume Versions:** Generate and switch between multiple versions (`v1`, `v2`, ...) with different tones or sections.
- **Section-Wise Customization & Tone:** Choose which sections to tailor (`Summary`, `Skills`, `Experience`, `Projects`) and writing tone (`Professional`, `Concise`, `Executive`).
- **Cover Letter Generator:** One-click role-specific cover letter with subject line, key talking points, and copy button.
- **Real-Time Streaming (SSE):** Streams customization progress and live character count over `POST /api/v1/resumes/customize/stream`.
- **Authentication & Saved History:** Optional JWT sign-in/registration backed by SQLAlchemy (`SQLite` by default, configurable via `DATABASE_URL`) to save, reload, and delete past runs. Guest mode works without logging in.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS v4 |
| **Backend** | Python 3.10+, FastAPI, Pydantic v2, Uvicorn |
| **LLM Provider & Model** | Google Gemini API via `google-genai` SDK (`gemini-3.5-flash`) |
| **Document Parsing & Export** | `PyMuPDF`, `python-docx`, `ReportLab` |
| **Database & Auth** | SQLAlchemy 2.0 (SQLite / PostgreSQL), `PyJWT`, PBKDF2-HMAC-SHA256 |
| **Tooling & QA** | `pytest`, `ruff`, `mypy` (strict), ESLint, TypeScript `tsc` |

---

## Architecture

```text
┌──────────────────────────────────────────────────────────────────┐
│                 Next.js Frontend (client-frontend/)              │
│  - Resume Upload (PDF/DOCX) + Job Description Input              │
│  - Section & Tone Controls + Auth Modal + History Drawer         │
│  - Live SSE Stream + ATS Preview + Quick Edit + Diff + Exports   │
└───────────────────────────────┬──────────────────────────────────┘
                                │ REST + SSE (/api/v1/*)
                                ▼
┌──────────────────────────────────────────────────────────────────┐
│                   FastAPI Backend (backend/)                     │
│  - ResumeParserService (PyMuPDF / python-docx / Scanned PDF)     │
│  - Prompt Engineering (Truthfulness + Document Validation)       │
│  - GeminiLLMClient (google-genai async + streaming)              │
│  - ResumeExporterService (1-page PDF, DOCX, TXT w/ hyperlinks)   │
│  - Auth & History Repositories (SQLAlchemy + JWT)                │
└───────────────────────────────┬──────────────────────────────────┘
                                │ Structured JSON / Multimodal
                                ▼
┌──────────────────────────────────────────────────────────────────┐
│              Google Gemini API (gemini-3.5-flash)                │
└──────────────────────────────────────────────────────────────────┘
```

---

## How to Use

1. **Upload Your Resume:** Drag and drop (or click to browse) your current `.pdf` or `.docx` resume in the **Resume Upload** box.
2. **Paste the Job Description:** Paste the full job posting (at least 50 characters) into **Job Description**, or click **Load sample JD** to test immediately.
3. **Choose Sections & Tone (Optional):** Select which sections to tailor (`Summary`, `Skills`, `Experience`, `Projects`) and pick a tone (`Professional`, `Concise`, or `Executive`).
4. **Click "Customize Resume":** Watch live streaming progress, then explore the 4 output tabs:
   - **Tailored Resume:** Toggle **Highlight Keywords** to verify JD keyword coverage, use **Quick Edit** to tweak contact links/summary/skills/bullets inline, and download as **PDF**, **DOCX**, or **TXT** (or click **Copy**).
   - **Match & ATS Score:** Inspect your baseline JD Match %, ATS Readiness %, matched keywords, and click any **`+ Keyword`** chip you genuinely know to add it to your tailored resume.
   - **Compare / Diff:** Switch between **Unified Diff** and **Side-by-Side** views to see every change.
   - **Cover Letter:** Click **Generate Cover Letter** to draft a tailored cover letter for the same role.
5. **Save History (Optional):** Click **Sign In / Save History** in the top bar to create an account and automatically save tailored runs to **Saved History**.

---

## Local Setup & Running

### 1. Backend (`backend/`)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
# Edit .env and set GEMINI_API_KEY=<your-google-ai-studio-key>
make dev
```

The FastAPI server runs on `http://localhost:8000` (Swagger UI at `http://localhost:8000/docs`).

Run backend quality checks & tests:
```bash
cd backend
make check   # runs ruff lint, strict mypy, and pytest
```

### 2. Frontend (`client-frontend/`)

```bash
cd client-frontend
cp .env.example .env.local
# Ensure NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
npm install
npm run dev
```

Open `http://localhost:3000` in your browser.

---

## Deployment

- **Backend (`backend/`):** Deploy to **Render**, **Railway**, or **Google Cloud Run** using `backend/Dockerfile`. Configure:
  - `GEMINI_API_KEY`
  - `JWT_SECRET_KEY` (a strong random secret)
  - `CORS_ORIGINS=["https://<your-vercel-app>.vercel.app"]`
  - `DATABASE_URL` (optional PostgreSQL URL for persistent multi-instance history)
- **Frontend (`client-frontend/`):** Deploy to **Vercel** with **Root Directory** set to `client-frontend` and `NEXT_PUBLIC_API_BASE_URL` pointing to your deployed backend URL.

---

## Known Limitations & Trade-Offs

- **Default SQLite Storage:** Locally and by default, saved user history is stored in `backend/app.db` (SQLite). On ephemeral container hosts (e.g., Render free tier), set `DATABASE_URL` to a managed PostgreSQL instance if you want history to persist across container restarts.
- **LLM-Estimated Scores:** `Match Score` and `ATS Readiness Score` are structured LLM assessments rather than deterministic vendor-specific ATS parsers.
- **Scanned PDFs:** Image-only PDFs are handled via Gemini multimodal fallback (`types.Part.from_bytes`), which incurs slightly higher latency than text-based PDFs.

---

## AI Tools & Models Used

- **Runtime LLM Provider:** Google Gemini API (`gemini-3.5-flash`) via the official `google-genai` Python SDK for structured JSON resume tailoring, ATS/match analysis, cover letter generation, SSE streaming, and multimodal scanned-PDF extraction.
- **Development Assistant:** Antigravity IDE / AI coding assistant used for project scaffolding, prompt engineering iteration, test generation, and deployment configuration.
