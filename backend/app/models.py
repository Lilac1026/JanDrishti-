from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey
from .db import Base


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True)
    tracking_id = Column(String(30), unique=True, index=True, nullable=False)
    text = Column(Text, nullable=False)
    original_text = Column(Text)
    translated_text = Column(Text)
    language = Column(String(20), default="en")
    language_name = Column(String(50), default="English")

    district = Column(String(100), index=True, nullable=False)
    ward_block = Column(String(120))
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)

    client_phone = Column(String(40))
    client_email = Column(String(255))
    input_channel = Column(String(20), default="text")

    category = Column(String(80), default="Other")
    subcategory = Column(String(100), default="General")
    summary = Column(Text)
    translated_summary = Column(Text)

    severity_score = Column(Float, default=50)
    urgency_score = Column(Float, default=3)
    affected_population = Column(Float, default=50)
    vulnerability_score = Column(Float, default=50)
    confidence_score = Column(Float, default=80)
    pni_score = Column(Float, default=0)
    priority = Column(String(20), default="MEDIUM")
    status = Column(String(20), default="new", index=True)

    # Spatial duplicate/master grouping for civic hotspot deduplication.
    master_complaint_id = Column(Integer, ForeignKey("complaints.id"), index=True)
    duplicate_group_id = Column(String(80), index=True)
    is_master = Column(Integer, default=1)

    audio_path = Column(String(500))
    active_scheme = Column(String(150))

    # Closed-loop resolution fields. These are additive so old SQLite databases
    # can be upgraded without deleting existing complaints.
    resolved_at = Column(DateTime)
    resolution_note = Column(Text)
    resolution_evidence_path = Column(String(500))
    resolved_by = Column(String(100))
    citizen_verification = Column(String(20), default="pending")  # pending/confirmed/rejected
    citizen_feedback = Column(Text)
    verified_at = Column(DateTime)
    reopened_count = Column(Integer, default=0)
    resolution_cycle = Column(Integer, default=0)
    resolution_ai_confidence = Column(Float, default=0)
    resolution_ai_summary = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class StatusUpdate(Base):
    __tablename__ = "status_updates"

    id = Column(Integer, primary_key=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"), index=True)
    status = Column(String(20))
    message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)
    complaint_id = Column(Integer, nullable=False, index=True)
    notification_type = Column(String(50))
    message = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)


class DecisionInsight(Base):
    __tablename__ = "decision_insights"

    id = Column(Integer, primary_key=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"), unique=True, index=True, nullable=False)

    base_pni = Column(Float, default=0)
    cluster_volume_score = Column(Float, default=0)
    deprivation_score = Column(Float, default=50)
    population_density_score = Column(Float, default=50)
    infrastructure_deficit_score = Column(Float, default=50)
    context_vulnerability_score = Column(Float, default=50)
    enhanced_pni = Column(Float, default=0)

    project_recommendation = Column(Text)
    responsible_department = Column(String(150))
    recommended_action = Column(Text)
    active_scheme = Column(String(150))
    reasoning = Column(Text)
    context_source = Column(String(150))
    source_image_path = Column(String(500))

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class GovernmentTicket(Base):
    __tablename__ = "government_tickets"

    id = Column(Integer, primary_key=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id"), unique=True, index=True, nullable=False)
    ticket_id = Column(String(80), unique=True, index=True, nullable=False)
    department = Column(String(150))
    project = Column(Text)
    external_status = Column(String(40), default="OPEN")
    integration = Column(String(80), default="local_mock_government_api")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
