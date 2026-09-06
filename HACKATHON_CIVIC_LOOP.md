# JanDrishti AI — Complete Civic Intelligence Loop

This release turns the project from complaint intake into a closed-loop civic intelligence platform:

Citizen report → AI understanding → automatic location → PNI/context scoring → spatial consensus → department recommendation → government work order → resolution evidence → AI before/after verification → citizen confirmation/reopen → historical accountability.

## Major capabilities

- Text, voice and image complaint intake.
- Gemini image analysis with structured extraction.
- Citizen location via browser GPS or map click; raw latitude/longitude fields are hidden.
- Reverse geocoding through the backend so district/locality can be auto-filled.
- Geographic complaint clustering using real coordinates.
- Community signal strength and recurring-problem detection.
- Explainable Public Need Index and action recommendation.
- Admin workflow: new → reviewed → dispatched → resolved.
- Citizen verification after resolution: fixed / still present.
- Rejected verification automatically reopens the complaint and reopens the mock government ticket.
- Resolution evidence upload.
- Gemini before/after image comparison when the original complaint contains an image.
- Browser/in-app citizen status notifications through the tracking page.
- Resolved complaints are archived from the default admin active list, but are never deleted from the database.
- Additive SQLite schema upgrade so existing databases are preserved.
- Admin metrics for average resolution time, verification rate and reopenings.

## Important operational note

The government connector remains a local mock adapter because no municipal API credentials were supplied. It is intentionally structured so a real municipal/work-order adapter can replace it later.

Browser notifications require the citizen to grant notification permission. The tracking page also polls automatically, so the status remains visible even if browser notifications are denied.

## Run

1. Keep your existing `backend/.env` and Gemini key.
2. Replace the project with this ZIP or copy the changed files into your running folder.
3. Start the FastAPI/Uvicorn backend normally.
4. Hard refresh the browser (`Ctrl+F5`).
5. For the best demo, run `python seed.py` against an empty demo database and show the map + admin workflow.
