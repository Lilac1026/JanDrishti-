from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from .config import settings

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    pass


def ensure_schema():
    """Additive schema upgrade for the hackathon's existing SQLite database."""
    inspector = inspect(engine)
    if "complaints" not in inspector.get_table_names():
        return
    existing = {c["name"] for c in inspector.get_columns("complaints")}
    additions = {
        "resolved_at": "DATETIME",
        "resolution_note": "TEXT",
        "resolution_evidence_path": "VARCHAR(500)",
        "resolved_by": "VARCHAR(100)",
        "citizen_verification": "VARCHAR(20) DEFAULT 'pending'",
        "citizen_feedback": "TEXT",
        "verified_at": "DATETIME",
        "reopened_count": "INTEGER DEFAULT 0",
        "resolution_cycle": "INTEGER DEFAULT 0",
        "resolution_ai_confidence": "FLOAT DEFAULT 0",
        "resolution_ai_summary": "TEXT",
        "master_complaint_id": "INTEGER",
        "duplicate_group_id": "VARCHAR(80)",
        "is_master": "INTEGER DEFAULT 1",
    }
    if not additions:
        return
    with engine.begin() as conn:
        for name, definition in additions.items():
            if name not in existing:
                conn.execute(text(f"ALTER TABLE complaints ADD COLUMN {name} {definition}"))


def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
