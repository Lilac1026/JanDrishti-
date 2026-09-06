from datetime import datetime, timedelta
from app.db import Base, engine, SessionLocal, ensure_schema
from app.models import Complaint, StatusUpdate, Notification, DecisionInsight, GovernmentTicket
from app.ai import fallback
from app.services.intelligence import enrich_complaint

Base.metadata.create_all(bind=engine)
ensure_schema()
db = SessionLocal()

if db.query(Complaint).count() == 0:
    samples = [
        ("Market road has a huge pothole and bikes are falling.", "Indore", "Ward 56", 22.7196, 75.8577, "new"),
        ("Large pothole on the same road near the bus stop.", "Indore", "Ward 56", 22.7200, 75.8580, "reviewed"),
        ("Road surface is broken and unsafe for school children.", "Indore", "Ward 56", 22.7204, 75.8574, "dispatched"),
        ("Streetlight is not working on the road used by school children.", "Indore", "Ward 48", 22.725, 75.890, "resolved"),
        ("Water pipeline has been leaking for three days near school.", "Indore", "Ward 12", 22.735, 75.840, "new"),
        ("Garbage is piling up beside the park.", "Indore", "Ward 32", 22.701, 75.875, "reviewed"),
        ("Drain is blocked and water is flooding the street.", "Bhopal", "Ward 21", 23.2599, 77.4126, "new"),
        ("Potholes returned after a previous repair.", "Indore", "Ward 56", 22.7199, 75.8579, "reopened"),
    ]
    for i, (text, district, ward, lat, lon, status) in enumerate(samples, 1):
        a = fallback(text); lang = "hi" if any("\u0900" <= q <= "\u097f" for q in text) else "en"
        c = Complaint(tracking_id=f"JD-DEMO{i:04d}", text=text, original_text=text, translated_text=text, language=lang, language_name="Hindi" if lang == "hi" else "English", district=district, ward_block=ward, lat=lat, lon=lon, input_channel="text", category=a["category"], subcategory=a["subcategory"], summary=a["summary"], translated_summary=text, severity_score=a["severity_score"], urgency_score=a["urgency_score"], affected_population=a["affected_population"], vulnerability_score=a["vulnerability_score"], confidence_score=a["confidence_score"], pni_score=a["pni_score"], priority=a["priority"], status=status)
        db.add(c); db.flush(); enrich_complaint(db, c, a)
        db.add(StatusUpdate(complaint_id=c.id, status="new", message="Demo complaint received and analyzed."))
        if status in {"reviewed", "dispatched", "resolved"}: db.add(StatusUpdate(complaint_id=c.id, status="reviewed", message="Demo complaint reviewed by civic operations."))
        if status in {"dispatched", "resolved"}: db.add(StatusUpdate(complaint_id=c.id, status="dispatched", message="Demo field team dispatched."))
        if status == "resolved":
            c.resolved_at = datetime.utcnow() - timedelta(hours=7); c.resolution_note = "Demo repair completed."; c.citizen_verification = "confirmed"; c.verified_at = datetime.utcnow() - timedelta(hours=1); c.resolution_cycle = 1
            db.add(StatusUpdate(complaint_id=c.id, status="resolved", message="Demo complaint resolved; citizen verified the repair."))
        if status == "reopened":
            c.reopened_count = 1; c.resolution_cycle = 1; c.citizen_verification = "rejected"
            c.resolution_note = "Previous demo repair completed but issue returned."
            db.add(StatusUpdate(complaint_id=c.id, status="resolved", message="Previous repair completed.")); db.add(StatusUpdate(complaint_id=c.id, status="reopened", message="Citizen reported the issue returned."))
        db.add(Notification(complaint_id=c.id, notification_type="seed", message=f"Demo complaint {c.tracking_id} available for the hackathon demo."))
    db.commit()

print("Seed complete.")
