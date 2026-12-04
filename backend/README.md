# Backend (FastAPI + Gemini API)

Production-structured Python FastAPI backend for the **Resume Customizer Web App**.

## Features Implemented

- **Resume Parsing (`PyMuPDF` + `python-docx`)**: Extracts and normalizes text from `.pdf` and `.docx` uploads (including Word tables), with size, type, encryption, and empty-content validation.
- **Gemini AI Customization (`google-genai`)**: Uses async structured outputs (`response_schema`) with `gemini-3.5-flash` (configurable) to rewrite summaries, prioritize matching skills, tailor experience bullets, suggest missing keywords, and estimate match & ATS scores.
- **Multi-Format Export (`ReportLab`, `python-docx`, TXT)**: Generates downloadable `.pdf`, `.docx`, and `.txt` files from the customized resume.
- **Cover Letter Generation**: Generates a tailored cover letter from the candidate's resume text and target job description.
- **Centralized Error Handling**: Consistent JSON error responses for invalid file types (`415`), oversized uploads (`413`), validation/parse issues (`422`), missing API key (`503`), rate limits (`429`), timeouts (`504`), and upstream LLM failures (`502`).

## Project Structure

```text
backend/
├── app/
│   ├── api/
│   │   ├── deps.py                   # Dependency injection (settings, parser, LLM, exporter)
│   │   └── v1/
│   │       ├── endpoints/
│   │       │   ├── health.py         # /api/v1/health, /api/v1/ready
│   │       │   └── resumes.py        # /api/v1/resumes/{customize,export,cover-letter}
│   │       └── router.py             # Aggregates v1 routers
│   ├── core/
│   │   ├── config.py                 # Pydantic Settings loaded from .env
│   │   ├── exceptions.py             # Typed AppError hierarchy & handlers
│   │   └── logging.py                # Centralized logging configuration
│   ├── models/                       # Domain / ORM models (reserved for persistence)
│   ├── repositories/                 # Data access layer (reserved for persistence)
│   ├── schemas/
│   │   ├── common.py                 # Health & root response schemas
│   │   └── resume.py                 # Resume customization, analysis, export & cover letter schemas
│   ├── services/
│   │   ├── llm_client.py             # Async Google Gen AI SDK wrapper
│   │   ├── prompts.py                # System & user prompt engineering
│   │   ├── resume_customizer.py      # Core customization & cover letter orchestration
│   │   ├── resume_exporter.py        # PDF, DOCX, and TXT generation
│   │   └── resume_parser.py          # PDF & DOCX text extraction
│   ├── utils/                        # Shared helpers
│   └── main.py                       # App factory, lifespan, CORS, router mount
├── tests/
│   ├── api/v1/
│   │   ├── test_health.py
│   │   └── test_resumes.py
│   ├── unit/
│   │   ├── test_config.py
│   │   ├── test_llm_client.py
│   │   ├── test_resume_exporter.py
│   │   └── test_resume_parser.py
│   └── conftest.py
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── Makefile
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

## Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
# Add your Google AI Studio API key to .env as GEMINI_API_KEY=...
```

## Common Commands

```bash
make dev        # Run FastAPI dev server on http://localhost:8000
make test       # Run pytest suite
make lint       # Run ruff linter
make format     # Format code with ruff
make typecheck  # Run strict mypy checks
make check      # Run lint + typecheck + tests
```

## API Endpoints

- `GET /` — Service metadata
- `GET /api/v1/health` — Liveness probe
- `GET /api/v1/ready` — Readiness probe
- `POST /api/v1/resumes/customize` — Multipart upload (`resume_file`, `job_description`, optional `sections`, optional `tone`)
- `POST /api/v1/resumes/export` — Export tailored resume as `pdf`, `docx`, or `txt`
- `POST /api/v1/resumes/cover-letter` — Generate a tailored cover letter
- `GET /docs` — Swagger UI
- `GET /redoc` — ReDoc documentation
