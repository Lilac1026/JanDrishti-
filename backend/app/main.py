from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import Base, engine, SessionLocal, ensure_schema
from .routers import ingest, admin, intelligence
from .services.intelligence import backfill

app = FastAPI(title=settings.APP_NAME, version="4.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)

# create_all only adds missing tables; it does not delete existing complaint data.
Base.metadata.create_all(bind=engine)
ensure_schema()
try:
    session = SessionLocal()
    backfill(session)
    session.close()
except Exception as exc:
    print("Decision-support backfill skipped:", exc)

app.include_router(ingest.router)
app.include_router(admin.router)
app.include_router(intelligence.router)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

@app.get("/health")
def health():
    return {"status": "ok", "service": "jandrishti", "version": "4.0.0"}


@app.get("/docs-info")
def docs_info():
    return {
        "docs": "/docs",
        "health": "/health",
        "features": [
            "multilingual text and voice",
            "Gemini structured complaint extraction",
            "SQLite civic context analytics",
            "spatial hotspot volume scoring",
            "deprivation and infrastructure deficit fusion",
            "project recommendations",
            "mock government ticket adapter",
            "image analysis endpoint",
            "Leaflet/OpenStreetMap hotspot map",
        ],
    }


# Mount the citizen UI last so it cannot shadow API routes such as /health.
front = Path(__file__).resolve().parents[2] / "frontend"
if front.exists():
    app.mount("/", StaticFiles(directory=front, html=True), name="frontend")
    