# AI Resume Reviewer

AI Resume Reviewer helps job seekers understand how well their resume matches a specific job description. A user uploads a PDF resume, pastes a job description, and receives an AI-generated match score with an explanation of strengths, gaps, and recommended improvements.

## The User Problem

Job seekers often apply to roles without knowing whether their resume clearly demonstrates the requirements in the job description. Existing resume tools can be expensive, generic, or difficult to interpret. This project provides a focused way to compare one resume against one role and turn the result into practical next steps.

## Target Users

The initial user base is:

- Job seekers tailoring resumes for individual applications
- Students and recent graduates learning how to improve their resumes
- Career changers identifying missing skills or experience

Anonymous reviews remain public. Signed-in users can save reviews, browse history, open details, and preview their private uploaded PDF.

## Tech Stack

### Frontend

- React
- TypeScript
- Vite
- CSS

### Backend

- Python
- FastAPI
- Uvicorn
- `pypdf` for extracting text from uploaded PDF resumes
- `python-dotenv` for environment variables
- Google GenAI SDK with Gemini for resume analysis
- Supabase Auth, Postgres, and private Storage for accounts and saved reviews

## Architecture

The project is split into two processes:

```text
React/Vite frontend
        │
        │ multipart/form-data
        ▼
FastAPI backend
        │
        ▼
routes.py
        │
        ▼
review_service.py
        ├── pdf_service.py       Extracts resume text
        └── gemini_client.py     Sends the review prompt to Gemini
```

Authenticated requests additionally use this flow:

```text
Frontend session token
        │
        ▼
auth dependency verifies the token with Supabase
        │
        ▼
saved_review_service.py
        │
        ▼
review_repository.py
        ├── Supabase Storage   Stores private PDF files
        └── Supabase Postgres  Stores review metadata and analysis
```

### Frontend responsibilities

- Collect the PDF resume and job description
- Validate the basic form inputs
- Submit the request to the backend
- Display loading and error states
- Render the structured review result, including the score, category scores, strengths, gaps, and recommendations

### Backend responsibilities

- `main.py`: Creates the FastAPI application, loads environment variables, configures CORS, and registers routes.
- `routes/routes.py`: Handles HTTP input and output for review, history, and detail endpoints.
- `services/review_service.py`: Coordinates PDF extraction, prompt construction, and AI review generation.
- `services/pdf_service.py`: Extracts text from PDF bytes.
- `clients/gemini_client.py`: Owns the Gemini client and model request.
- `dependencies/auth.py`: Verifies Supabase access tokens.
- `services/saved_review_service.py`: Coordinates AI analysis and saving an authenticated review.
- `repositories/review_repository.py`: Stores and retrieves review records and private PDFs through Supabase.

Logged-out reviews are processed without persistence. Logged-in reviews save the PDF, job description, analysis, and timestamp.

## User Flow

1. The user opens the web application.
2. The user chooses a PDF resume from their local files.
3. The user pastes a target job description.
4. The frontend validates that both fields are present and that the file is a PDF.
5. The frontend sends both values to the backend as multipart form data.
6. The backend reads the PDF bytes and extracts its text.
7. The review service builds a detailed evaluation prompt.
8. Gemini compares the resume with the job description and returns a structured analysis.
9. The frontend displays the overall score, category scores, supporting evidence, gaps, and recommendations.

## API Contract

### `POST /api/review-resume`

Request fields:

- `resumeFile`: PDF file
- `jobDescription`: Plain-text job description

The intended analysis shape is:

```json
{
  "jobRole": "Python Software Engineer",
  "matchScore": 82,
  "matchLevel": "Strong",
  "summary": "The resume is a strong match for the role.",
  "categoryScores": {
    "requiredSkills": {
      "score": 26,
      "maximum": 30,
      "explanation": "The resume demonstrates most required skills."
    }
  },
  "strengths": [],
  "gaps": [],
  "recommendations": []
}
```

The backend recalculates `matchScore` from the six category scores rather than trusting Gemini's total. It also validates that every category score is an integer within its configured maximum and derives `matchLevel` from the calculated total.

Job descriptions are treated as untrusted input. Gemini first returns an `inputValidation` result indicating whether the text is a plausible job description. The backend rejects invalid or instruction-like content with HTTP `400` before saving the review or uploading the PDF. Resume and job-description text are delimited in the prompt, and commands inside user-provided content are treated as data rather than instructions.

The review prompt evaluates only resume evidence connected to stated job requirements and records the relevance of strengths and gaps.

## Local Development Setup

### Prerequisites

- Python 3.9 or newer
- Node.js and npm
- A Google Gemini API key
- A Supabase project

### Install backend dependencies

From the project root:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Install frontend dependencies:

```bash
cd frontend
npm install
```

Install backend test dependencies:

```bash
cd backend
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

The backend tests mock Gemini, Supabase Auth, Supabase Storage, and PostgREST. They do not require API keys, a Supabase project, network access, or a running database.

### Configure Supabase

1. Create a project in the [Supabase dashboard](https://supabase.com/dashboard).
2. Open **SQL Editor** in the new project.
3. Copy and run [`backend/schema.sql`](backend/schema.sql).
4. Confirm that the following were created:
   - `profiles` table
   - `reviews` table
   - Private `resumes` Storage bucket
5. In **Authentication → Providers**, enable Email authentication.
6. Disable email confirmation for local testing if you want users to sign in immediately.
7. Open **Project Settings → API Keys** and copy the project URL, anon key, and service-role key.

The service-role key is backend-only. Never place it in frontend code or commit it to Git.

### Configure the root `.env`

Create one `.env` file in the project root:

```env
GOOGLE_API_KEY=your-gemini-api-key

SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key

FRONTEND_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

MAX_REQUEST_BYTES=7340032
MAX_RESUME_BYTES=5242880
MAX_JOB_DESCRIPTION_CHARS=20000
MAX_PDF_PAGES=3

VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
```

The root `.env` is loaded by the backend and Vite. Only variables beginning with `VITE_` are exposed to the frontend. Keep `.env` out of version control.

## Start the Development Servers

Start the backend from the `backend` directory:

```bash
cd backend
source .venv/bin/activate
uvicorn main:app --reload
```

Start the frontend in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

The frontend is typically available at `http://localhost:5173` and the backend at `http://localhost:8000`.

Supabase is hosted, so there is no separate database process to start locally. The backend connects to the Supabase project using the values in the root `.env`.

## Local Testing Checklist

1. Open `http://localhost:5173`.
2. Submit a review while logged out. It should display without being saved.
3. Click **Sign in**, create an account, and sign in.
4. Submit another review. The button should say **Review and save**.
5. Open **History** and confirm that the saved review shows its job role, score, and timestamp.
6. Open the saved review and confirm that the analysis and private PDF preview load.
7. In Supabase, verify the user under **Authentication**, the profile under `profiles`, the review under `reviews`, and the PDF under **Storage → resumes**.

Run the backend test suite from `backend/`:

```bash
pytest
```

The configured coverage threshold is 90 percent. To run tests without the coverage threshold, use `pytest --no-cov`.

The frontend uses `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, and optionally `VITE_API_URL`. Only the Supabase anon key belongs in frontend environment variables; never expose the service-role key. Email addresses are normalized to lowercase. Signup passwords are checked in the frontend for at least 8 characters, uppercase, lowercase, a number, and two special characters. This browser check is usability-only; configure Supabase Auth's minimum password length in the Supabase dashboard, while the full composition rule would require a Supabase Auth hook or separate server-controlled signup flow. Google OAuth is intentionally not implemented yet.

The backend accepts configurable `FRONTEND_ORIGINS`, `MAX_REQUEST_BYTES`, `MAX_RESUME_BYTES`, `MAX_JOB_DESCRIPTION_CHARS`, and `MAX_PDF_PAGES`. It validates the PDF signature and parses it strictly before review or storage.
