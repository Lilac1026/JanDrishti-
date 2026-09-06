# JanDrishti AI — No-Docker Civic Intelligence

This version keeps the existing citizen/admin UI and adds the decision-support pieces from the architecture: Gemini voice/text intelligence, optional image analysis API, multilingual adapters, spatial volume scoring, synthetic ward deprivation context, synthetic infrastructure deficit context, enhanced PNI, explainable project recommendations, and a local government-ticket adapter.

## What is implemented
- Citizen web portal: text + microphone voice reporting.
- Gemini 2.5 Flash: speech-to-text, multilingual complaint extraction and structured JSON.
- Existing complaint text field is populated with the Gemini transcript; no new AI-result UI is required.
- SQLite + SQLAlchemy persistence.
- Ward context fusion: deprivation, population density, vulnerability and infrastructure deficit.
- Spatial hotspot volume scoring using a SQLite-friendly geographic radius calculation.
- Enhanced PNI combining AI need, urgency, local complaint volume, deprivation and infrastructure deficit.
- Explainable project recommendation, department and scheme suggestion.
- Admin dashboard review/status workflow.
- Dispatch creates a local/mock government ticket; resolve closes the ticket.
- Public tracking endpoint.
- `/api/ingest/image` is ready for Gemini image analysis even though the existing citizen UI is intentionally unchanged.

## Important data note
`data/ward_context.json` and `data/infrastructure.json` are **synthetic demo data**, included only to make the architecture demonstrable without claiming real Census or municipal infrastructure records. Replace them with verified datasets before deployment.

## Local Windows / no Docker
1. Open CMD in `backend`.
2. Create/activate your virtual environment.
3. Install: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env`.
5. Put your Gemini key in `backend/.env`.
6. Run: `uvicorn app.main:app --reload`
7. Open `http://127.0.0.1:8000/`
8. Admin: `http://127.0.0.1:8000/admin/`
9. API docs: `http://127.0.0.1:8000/docs`

Gemini voice does not require a Bhashini key. Bhashini remains optional for multilingual ASR/translation and its local ASR path may require `ffmpeg` on Windows.

Admin defaults: `admin` / `jandrishti2024` (change before real deployment).



## Interactive map

The citizen portal and admin console use Leaflet with real OpenStreetMap tiles. The citizen report form includes a map picker: click a location to update the existing latitude and longitude fields, or use the browser location button. The public and admin maps visualize aggregated complaint hotspots from the JanDrishti backend.
