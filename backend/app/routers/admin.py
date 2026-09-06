from datetime import datetime, timedelta
from collections import Counter
from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, File, UploadFile
from sqlalchemy.orm import Session

from ..db import db
from ..models import Complaint, StatusUpdate, Notification, DecisionInsight, GovernmentTicket
from ..security import token, admin_required
from ..config import settings
from ..services.government import create_ticket, status_for_complaint

router = APIRouter()
ACTIVE_STATUSES = {"new", "reviewed", "dispatched", "reopened"}
VALID_STATUSES = ACTIVE_STATUSES | {"resolved"}
TRANSITIONS = {
    "new": {"reviewed"},
    "reviewed": {"dispatched", "resolved"},
    "dispatched": {"resolved"},
    "reopened": {"reviewed", "dispatched"},
    "resolved": set(),
}


@router.post("/api/admin/login")
def login(x: dict):
    if x.get("username") != settings.ADMIN_USERNAME or x.get("password") != settings.ADMIN_PASSWORD:
        raise HTTPException(401, "Invalid username or password")
    return {"access_token": token("admin")}


def guard(authorization: str = Header(None)):
    admin_required(authorization)


def _complaint_dict(x):
    return {
        "id": x.id, "tracking_id": x.tracking_id, "category": x.category,
        "subcategory": x.subcategory, "summary": x.summary, "original_text": x.original_text,
        "translated_text": x.translated_text, "district": x.district, "ward_block": x.ward_block,
        "lat": x.lat, "lon": x.lon, "pni_score": x.pni_score, "urgency_score": x.urgency_score,
        "severity_score": x.severity_score, "affected_population": x.affected_population,
        "vulnerability_score": x.vulnerability_score, "confidence_score": x.confidence_score,
        "priority": x.priority, "status": x.status, "input_channel": x.input_channel,
        "active_scheme": x.active_scheme, "created_at": x.created_at, "updated_at": x.updated_at,
        "resolved_at": x.resolved_at, "resolution_note": x.resolution_note,
        "resolution_evidence_url": ("/uploads/" + Path(x.resolution_evidence_path).name) if x.resolution_evidence_path else None,
        "citizen_verification": x.citizen_verification or "pending",
        "citizen_feedback": x.citizen_feedback, "reopened_count": x.reopened_count or 0,
        "resolution_cycle": x.resolution_cycle or 0,
        "resolution_ai_confidence": x.resolution_ai_confidence or 0,
        "resolution_ai_summary": x.resolution_ai_summary,
    }


@router.get("/api/admin/stats")
def stats(dbx: Session = Depends(db), _: None = Depends(guard)):
    xs = dbx.query(Complaint).all()
    today = datetime.utcnow().date()
    cats = Counter(x.category for x in xs)
    trend = []
    for i in range(13, -1, -1):
        day = datetime.utcnow().date() - timedelta(days=i)
        trend.append({"date": day.isoformat(), "count": sum(bool(x.created_at and x.created_at.date() == day) for x in xs)})
    resolved = [x for x in xs if x.resolved_at and x.created_at]
    avg_resolution_hours = round(sum((x.resolved_at - x.created_at).total_seconds() / 3600 for x in resolved) / len(resolved), 1) if resolved else 0
    verified = [x for x in xs if x.citizen_verification in {"confirmed", "rejected"}]
    return {
        "total_complaints": len(xs),
        "active_count": sum(x.status in ACTIVE_STATUSES for x in xs),
        "new_count": sum(x.status == "new" for x in xs),
        "reviewed_count": sum(x.status == "reviewed" for x in xs),
        "dispatched_count": sum(x.status == "dispatched" for x in xs),
        "reopened_count": sum(x.status == "reopened" for x in xs),
        "resolved_count": sum(x.status == "resolved" for x in xs),
        "today_count": sum(bool(x.created_at and x.created_at.date() == today) for x in xs),
        "critical_count": sum(x.priority == "CRITICAL" for x in xs),
        "high_count": sum(x.priority == "HIGH" for x in xs),
        "average_pni": round(sum(x.pni_score or 0 for x in xs) / len(xs), 1) if xs else 0,
        "government_ticket_count": dbx.query(GovernmentTicket).count(),
        "average_resolution_hours": avg_resolution_hours,
        "citizen_verification_rate": round(100 * len(verified) / len([x for x in xs if x.status == "resolved"]), 1) if any(x.status == "resolved" for x in xs) else 0,
        "citizen_confirmed_count": sum(x.citizen_verification == "confirmed" for x in xs),
        "citizen_rejected_count": sum(x.citizen_verification == "rejected" for x in xs),
        "recurring_count": sum((x.reopened_count or 0) > 0 for x in xs),
        "by_category": dict(cats), "trend": trend,
    }


@router.get("/api/admin/complaints")
def complaints(status: str = "", category: str = "", search: str = "", dbx: Session = Depends(db), _: None = Depends(guard)):
    q = dbx.query(Complaint)
    status = status.strip().lower()
    if status == "":
        q = q.filter(Complaint.status.in_(ACTIVE_STATUSES))
    elif status != "all":
        q = q.filter(Complaint.status == status)
    if category:
        q = q.filter(Complaint.category == category)
    xs = q.order_by(Complaint.created_at.desc()).all()
    if search:
        s = search.lower()
        xs = [x for x in xs if s in ((x.tracking_id or "") + (x.district or "") + (x.summary or "") + (x.category or "") + (x.original_text or "")).lower()]
    return [_complaint_dict(x) for x in xs]


@router.get("/api/admin/notifications")
def notifications(limit: int = 80, dbx: Session = Depends(db), _: None = Depends(guard)):
    xs = dbx.query(Notification).order_by(Notification.timestamp.desc()).limit(max(1, min(limit, 200))).all()
    return [{"complaint_id": x.complaint_id, "notification_type": x.notification_type, "message": x.message, "timestamp": x.timestamp} for x in xs]


@router.put("/api/admin/complaints/{cid}/status")
def update_status(cid: int, x: dict, dbx: Session = Depends(db), _: None = Depends(guard)):
    c = dbx.get(Complaint, cid)
    if not c:
        raise HTTPException(404, "Complaint not found")
    new = str(x.get("status") or "").strip().lower()
    if new not in VALID_STATUSES:
        raise HTTPException(400, "Invalid status")
    old = c.status or "new"
    if new == old:
        raise HTTPException(400, "Complaint is already in this status")
    if new not in TRANSITIONS.get(old, set()):
        raise HTTPException(409, f"Invalid workflow transition: {old} → {new}")

    note = (x.get("note") or "").strip() or {
        "reviewed": "Complaint reviewed by civic operations.",
        "dispatched": "Inspection team dispatched for field action.",
        "resolved": "Complaint marked resolved. Awaiting citizen verification.",
    }.get(new, "Complaint updated.")
    if new == "resolved" and len(note) < 8:
        raise HTTPException(400, "Please provide a meaningful resolution note.")

    try:
        now = datetime.utcnow()
        c.status = new
        c.updated_at = now
        if new == "resolved":
            c.resolved_at = now
            c.resolution_note = note
            c.resolved_by = settings.ADMIN_USERNAME
            c.citizen_verification = "pending"
            c.resolution_cycle = (c.resolution_cycle or 0) + 1
        if new in {"reviewed", "dispatched"} and old == "reopened":
            c.citizen_verification = "rejected"

        ticket = dbx.query(GovernmentTicket).filter(GovernmentTicket.complaint_id == c.id).first()
        insight = dbx.query(DecisionInsight).filter(DecisionInsight.complaint_id == c.id).first()
        if new == "dispatched" and ticket is None:
            payload = create_ticket(c, {
                "responsible_department": insight.responsible_department if insight else "Municipal Operations",
                "project_recommendation": insight.project_recommendation if insight else "Civic intervention",
            })
            ticket = GovernmentTicket(complaint_id=c.id, ticket_id=payload["ticket_id"], department=payload["department"], project=payload["project"], external_status=payload["status"], integration=payload["integration"])
            dbx.add(ticket)
        if ticket is not None:
            ticket.external_status = status_for_complaint(new)
            ticket.updated_at = now

        dbx.add(StatusUpdate(complaint_id=c.id, status=new, message=note))
        dbx.add(Notification(complaint_id=c.id, notification_type="status_change", message=note))
        if new == "resolved":
            dbx.add(Notification(complaint_id=c.id, notification_type="verification_required", message="Your complaint was marked resolved. Please verify whether the problem is actually fixed."))
        dbx.commit(); dbx.refresh(c)
        return {"ok": True, "complaint": _complaint_dict(c), "government_ticket": ticket.ticket_id if ticket else None, "government_status": ticket.external_status if ticket else None}
    except HTTPException:
        dbx.rollback(); raise
    except Exception as exc:
        dbx.rollback(); raise HTTPException(500, f"Could not update complaint status: {exc}")


@router.post("/api/admin/complaints/{cid}/resolution-evidence")
async def resolution_evidence(cid: int, file: UploadFile = File(...), dbx: Session = Depends(db), _: None = Depends(guard)):
    c = dbx.get(Complaint, cid)
    if not c:
        raise HTTPException(404, "Complaint not found")
    if c.status != "resolved":
        raise HTTPException(409, "Resolution evidence can be uploaded after marking the complaint resolved.")
    data = await file.read()
    if not data or len(data) > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, "Evidence file is empty or too large")
    mime = (file.content_type or "").lower()
    allowed = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
    if mime not in allowed:
        raise HTTPException(400, "Resolution evidence must be JPG, PNG or WEBP.")
    directory = Path(settings.UPLOAD_DIR); directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"resolution-{uuid.uuid4().hex}{allowed[mime]}"; path.write_bytes(data)
    c.resolution_evidence_path = str(path); c.updated_at = datetime.utcnow()
    comparison = None
    if c.id and dbx.query(DecisionInsight).filter(DecisionInsight.complaint_id == c.id).first():
        insight = dbx.query(DecisionInsight).filter(DecisionInsight.complaint_id == c.id).first()
        if insight and insight.source_image_path and Path(insight.source_image_path).exists():
            try:
                from ..services.image import compare_resolution
                before_path = Path(insight.source_image_path)
                before_mime = {".jpg":"image/jpeg", ".jpeg":"image/jpeg", ".png":"image/png", ".webp":"image/webp", ".gif":"image/gif", ".bmp":"image/bmp"}.get(before_path.suffix.lower(), "image/jpeg")
                comparison = compare_resolution(before_path.read_bytes(), before_mime, data, mime)
                c.resolution_ai_confidence = comparison["confidence_score"]
                c.resolution_ai_summary = comparison["summary"] + (f" Remaining issue: {comparison['remaining_issue']}" if comparison.get("remaining_issue") not in {"", "None visible."} else "")
                if not comparison["resolved"]:
                    c.citizen_verification = "rejected"
                    c.status = "reopened"
                    c.reopened_count = (c.reopened_count or 0) + 1
                    c.updated_at = datetime.utcnow()
                    c.resolution_ai_summary = "AI evidence check suggests the issue may still be present. " + c.resolution_ai_summary
                    dbx.add(StatusUpdate(complaint_id=c.id, status="reopened", message="Automated before/after evidence check suggests the civic issue may still be present. Complaint reopened for follow-up."))
                    dbx.add(Notification(complaint_id=c.id, notification_type="ai_reopened", message="AI evidence verification reopened the complaint because the reported issue may still be present."))
            except Exception as exc:
                c.resolution_ai_summary = "Evidence uploaded; automated before/after comparison unavailable."
                print("Resolution AI comparison unavailable:", exc)
    dbx.add(Notification(complaint_id=c.id, notification_type="resolution_evidence", message="Resolution evidence was uploaded for your complaint."))
    dbx.commit(); dbx.refresh(c)
    return {"ok": True, "resolution_evidence_url": "/uploads/" + path.name, "ai_comparison": comparison}


@router.get("/api/admin/government-tickets")
def government_tickets(dbx: Session = Depends(db), _: None = Depends(guard)):
    xs = dbx.query(GovernmentTicket).order_by(GovernmentTicket.updated_at.desc()).all()
    return [{"ticket_id": x.ticket_id, "complaint_id": x.complaint_id, "department": x.department, "project": x.project, "status": x.external_status, "integration": x.integration, "created_at": x.created_at, "updated_at": x.updated_at} for x in xs]

@router.get("/api/admin/intelligence/audit")
def operational_audit(dbx: Session = Depends(db), _: None = Depends(guard)):
    """Contractor/department-style SLA audit using the local government-ticket adapter."""
    now = datetime.utcnow()
    tickets = dbx.query(GovernmentTicket).all()
    rows = []
    for t in tickets:
        c = dbx.get(Complaint, t.complaint_id)
        if not c:
            continue
        end = c.resolved_at or now
        hours = max(0.0, (end - t.created_at).total_seconds() / 3600) if t.created_at else 0.0
        sla = 72.0 if c.priority == "CRITICAL" else 120.0 if c.priority == "HIGH" else 168.0
        rows.append({
            "ticket_id": t.ticket_id, "tracking_id": c.tracking_id, "department": t.department or "Municipal Operations",
            "status": t.external_status, "resolution_hours": round(hours, 1), "sla_hours": sla,
            "within_sla": bool(c.resolved_at and hours <= sla), "overdue": bool(not c.resolved_at and hours > sla),
            "priority": c.priority, "reopened_count": c.reopened_count or 0,
        })
    by_dept = {}
    for r in rows:
        d = r["department"]
        by_dept.setdefault(d, []).append(r)
    summary = []
    for dept, rs in by_dept.items():
        closed = [r for r in rs if r["status"] == "RESOLVED"]
        sla_closed = [r for r in closed if r["within_sla"]]
        avg = sum(r["resolution_hours"] for r in closed) / len(closed) if closed else 0
        score = round(100 * len(sla_closed) / len(closed), 1) if closed else 0
        reopen = sum(r["reopened_count"] for r in rs)
        summary.append({"department": dept, "tickets": len(rs), "closed": len(closed), "avg_resolution_hours": round(avg, 1), "sla_compliance": score, "reopened": reopen})
    return {"summary": sorted(summary, key=lambda x: x["sla_compliance"]), "tickets": sorted(rows, key=lambda x: x["resolution_hours"], reverse=True)}


@router.get("/api/admin/intelligence/trust-score")
def civic_trust_score(dbx: Session = Depends(db), _: None = Depends(guard)):
    """Transparent civic trust score from verification, closure and reopen signals."""
    xs = dbx.query(Complaint).all()
    resolved = [x for x in xs if x.status == "resolved" or x.resolved_at]
    verified = [x for x in resolved if x.citizen_verification in {"confirmed", "rejected"}]
    confirmed = [x for x in verified if x.citizen_verification == "confirmed"]
    reopened = sum(int(x.reopened_count or 0) for x in xs)
    if not xs:
        return {"score": 0, "label": "NO DATA", "components": {}}
    verification = 100 * len(confirmed) / len(verified) if verified else 50
    closure = 100 * len(resolved) / len(xs)
    reopen_penalty = min(30, reopened * 5)
    response = 100 * sum(1 for x in xs if x.status in {"resolved", "dispatched"}) / len(xs)
    score = round(max(0, min(100, 0.40 * verification + 0.30 * closure + 0.30 * response - reopen_penalty)), 1)
    label = "STRONG" if score >= 80 else "BUILDING" if score >= 60 else "NEEDS ATTENTION"
    return {"score": score, "label": label, "components": {"citizen_confirmation": round(verification, 1), "closure_rate": round(closure, 1), "action_rate": round(response, 1), "reopen_penalty": reopen_penalty}, "sample_size": len(xs)}
