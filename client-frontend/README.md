# Client Frontend (Next.js App Router)

Clean, responsive Next.js frontend for the **Resume Customizer Web App**, integrated with the Python FastAPI + Gemini backend.

## Features

- **Resume Upload**: Drag-and-drop or file picker supporting `.pdf` and `.docx` up to 5 MB with filename, size, and validation feedback.
- **Job Description Input**: Validation (minimum 50 characters), live character counter, and one-click sample JD loader.
- **Customization Controls**: Section-wise tailoring (`Summary`, `Skills`, `Experience`, `Projects`), tone selector (`Professional`, `Concise`, `Executive`), and multi-version history switching.
- **Rich Output Views**:
  - **Tailored Resume**: Formatted ATS-ready layout with Copy Text and **PDF / DOCX / TXT** downloads (`POST /api/v1/resumes/export`).
  - **Match & ATS Score**: Visual score gauges, matched vs. missing keyword suggestions, key changes, and ATS tips.
  - **Compare / Diff**: Unified and side-by-side comparison between extracted original text and tailored output.
  - **Cover Letter**: One-click tailored cover letter generator (`POST /api/v1/resumes/cover-letter`).

## Setup

```bash
cd client-frontend
cp .env.example .env.local
# Set NEXT_PUBLIC_API_BASE_URL=http://localhost:8000 (or your deployed backend URL)
npm install
npm run dev
```

Open `http://localhost:3000` in your browser while the FastAPI backend is running on port `8000`.
