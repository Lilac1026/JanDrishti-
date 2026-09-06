# JanDrishti AI — Architecture Feature Upgrade

## Changed existing files
- `backend/app/ai.py` — Gemini text extraction + Gemini audio transcription + structured JSON.
- `backend/app/config.py` — SQLite-first local configuration.
- `backend/app/db.py` — SQLite-safe SQLAlchemy connection.
- `backend/app/main.py` — new routers, analytics backfill, API/static route order.
- `backend/app/models.py` — DecisionInsight and GovernmentTicket tables.
- `backend/app/routers/admin.py` — enhanced admin data + government-ticket lifecycle.
- `backend/app/services/language.py` — offline-safe language detection fallback.
- `backend/seed.py` — demo data now receives context/PNI/recommendation enrichment.
- `backend/.env.example` — SQLite-first local environment.
- `backend/requirements.txt` — no PostgreSQL dependency required for local SQLite setup.
- `frontend/app.js` — existing fields are populated from the voice transcript/response; no new AI-result UI is required.
- `frontend/admin/admin.js` — existing complaint modal now surfaces decision-support context and ticket information.
- `README.md` — updated no-Docker architecture/setup.

## New files
- `backend/app/routers/intelligence.py`
- `backend/app/services/context.py`
- `backend/app/services/intelligence.py`
- `backend/app/services/recommendations.py`
- `backend/app/services/government.py`
- `backend/app/services/image.py`
- `data/ward_context.json`
- `data/infrastructure.json`

## Intentionally unchanged frontend UI
- `frontend/index.html` — unchanged.
- `frontend/style.css` — unchanged.
- `frontend/admin/index.html` — unchanged.
- `frontend/admin/admin.css` — unchanged.

## Architecture additions
1. Voice → Gemini speech-to-text → existing complaint field → Gemini structured extraction → SQLite.
2. Enhanced PNI adds spatial complaint volume, deprivation context and infrastructure deficit context.
3. Explainable project/department/scheme recommendations.
4. Local government ticket adapter: dispatch creates a ticket; resolution closes it.
5. Image-analysis API endpoint is ready for Gemini image input; no new citizen UI was added.

## Data disclaimer
The bundled ward/deprivation/infrastructure values are synthetic demo context. They must be replaced by verified Census/municipal/infrastructure datasets for a real deployment.

## Not implemented as a real external integration
- PostGIS: current local build intentionally stays SQLite-first; spatial calculations use a SQLite-compatible geographic radius/grid approach.
- Government ticket API: local mock adapter exists; a real government API contract/credentials are required for production.
