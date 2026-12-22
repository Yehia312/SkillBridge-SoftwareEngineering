# SkillBridge

SkillBridge is an intelligent career-gap analyzer MVP.

## Backend setup

From the repository root:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements.txt
```

Keep the virtual environment activated when starting the frontend. The development
command starts the API on port 8000 automatically. To run the API separately, use
`uvicorn backend.main:app --reload`.

```bash
# Optional manual API startup
uvicorn backend.main:app --reload
```

API documentation: http://127.0.0.1:8000/docs

## Frontend setup

From the same activated environment:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000. By default, the frontend connects to port 8000 on
the same host that served the page. Set `NEXT_PUBLIC_API_URL` in
`frontend/.env.local` when the API is hosted elsewhere. The API address must be
reachable from the user's browser. For a deployed frontend, set
`SKILLBRIDGE_FRONTEND_ORIGINS` on the backend to a comma-separated list of
allowed frontend origins.
Open the site and upload a text-based PDF CV; no account is required. The upload
response contains the AI analysis, ranked job matches, recommendations, and a
saved roadmap with progress tasks. Completing a task updates the saved progress.

Run tests from the repository root:

```bash
pytest -q
```

The current local MVP uses SQLite (`backend/skillbridge.db`, created automatically). Set `SKILLBRIDGE_SECRET_KEY` to a long random value before deploying; the built-in default is for local development only.

## Main MVP endpoints

- `POST /auth/register` and `POST /auth/login` — create an account / receive a JWT.
- `GET /auth/me` — current authenticated user.
- `POST /resumes/upload` — upload a text-based PDF CV (anonymous upload supported).
- `GET /resumes/{resume_id}` — retrieve the user's resume skills.
- `GET /jobs` — sample job catalogue.
- `POST /jobs/{job_id}/match?resume_id={resume_id}` — calculate match percentage and missing/matched skills.
- `POST /roadmaps/generate?resume_id={resume_id}&job_id={job_id}` — persist a learning roadmap.
- `POST /roadmaps/{roadmap_id}/tasks/{task_id}/complete` — mark a task complete and return updated progress.
- `GET /roadmaps/{roadmap_id}/progress` — retrieve saved progress.

The original candidate CRUD and stateless recommendation/roadmap/progress endpoints are retained for compatibility.

## CV extraction note

The upload endpoint runs `ai_engine/cv_analyzer.py` and its PDF, section, skill,
and evidence extractors. Anonymous uploads receive a temporary session token so
roadmap progress can be saved without showing a sign-in flow. It supports
text-based PDFs; scanned-image PDFs need OCR support.
