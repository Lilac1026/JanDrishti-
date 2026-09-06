from collections import Counter
from datetime import datetime, timedelta
import math

import requests
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from ..db import db
from ..models import Complaint, DecisionInsight, GovernmentTicket, StatusUpdate, Notification
from ..security import admin_required

router = APIRouter()
ACTIVE_STATUSES = {"new", "reviewed", "dispatched", "reopened"}


def guard(authorization: str = Header(None)):
    admin_required(authorization)


def _tracking_payload(c):
    updates = []
    return updates


@router.get("/api/location/reverse")
def reverse_location(lat: float, lon: float):
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HTTPException(400, "Invalid coordinates")
    try:
        r = requests.get(
            "https://nominatim.openstreetmap.org/reverse",
            params={"lat": lat, "lon": lon, "format": "jsonv2", "zoom": 18, "addressdetails": 1},
            headers={"User-Agent": "JanDrishti-AI-Hackathon/1.0"}, timeout=5,
        )
        r.raise_for_status()
        data = r.json(); a = data.get("address", {})
        district = a.get("city_district") or a.get("district") or a.get("city") or a.get("town") or a.get("county") or "Auto-detected area"
        ward = a.get("suburb") or a.get("neighbourhood") or a.get("quarter") or a.get("village") or ""
        label = data.get("display_name") or f"{lat:.5f}, {lon:.5f}"
        return {"district": district, "ward_block": ward, "label": label, "lat": lat, "lon": lon}
    except Exception:
        return {"district": "Auto-detected area", "ward_block": "", "label": f"{lat:.5f}, {lon:.5f}", "lat": lat, "lon": lon}


@router.get("/api/admin/intelligence/complaints/{cid}")
def complaint_intelligence(cid: int, dbx: Session = Depends(db), _: None = Depends(guard)):
    c = dbx.get(Complaint, cid)
    if not c: raise HTTPException(404, "Complaint not found")
    insight = dbx.query(DecisionInsight).filter(DecisionInsight.complaint_id == cid).first()
    ticket = dbx.query(GovernmentTicket).filter(GovernmentTicket.complaint_id == cid).first()
    return {
        "complaint": {"id": c.id, "tracking_id": c.tracking_id, "text": c.text, "original_text": c.original_text, "translated_text": c.translated_text, "category": c.category, "subcategory": c.subcategory, "summary": c.summary, "language": c.language, "language_name": c.language_name, "district": c.district, "ward_block": c.ward_block, "lat": c.lat, "lon": c.lon, "input_channel": c.input_channel, "severity_score": c.severity_score, "urgency_score": c.urgency_score, "affected_population": c.affected_population, "vulnerability_score": c.vulnerability_score, "confidence_score": c.confidence_score, "pni_score": c.pni_score, "priority": c.priority, "status": c.status, "active_scheme": c.active_scheme, "resolution_note": c.resolution_note, "resolution_evidence_url": "/uploads/" + c.resolution_evidence_path.split("/")[-1] if c.resolution_evidence_path else None, "resolution_ai_confidence": c.resolution_ai_confidence or 0, "resolution_ai_summary": c.resolution_ai_summary, "citizen_verification": c.citizen_verification, "citizen_feedback": c.citizen_feedback, "reopened_count": c.reopened_count or 0, "resolution_cycle": c.resolution_cycle or 0},
        "decision_support": None if not insight else {"base_pni": insight.base_pni, "cluster_volume_score": insight.cluster_volume_score, "deprivation_score": insight.deprivation_score, "population_density_score": insight.population_density_score, "infrastructure_deficit_score": insight.infrastructure_deficit_score, "context_vulnerability_score": insight.context_vulnerability_score, "enhanced_pni": insight.enhanced_pni, "project_recommendation": insight.project_recommendation, "responsible_department": insight.responsible_department, "recommended_action": insight.recommended_action, "active_scheme": insight.active_scheme, "reasoning": insight.reasoning, "context_source": insight.context_source, "source_image_path": insight.source_image_path},
        "government_ticket": None if not ticket else {"ticket_id": ticket.ticket_id, "department": ticket.department, "project": ticket.project, "status": ticket.external_status, "integration": ticket.integration, "created_at": ticket.created_at, "updated_at": ticket.updated_at},
    }


@router.get("/api/track/{tracking_id}")
def track_complaint(tracking_id: str, dbx: Session = Depends(db)):
    c = dbx.query(Complaint).filter(Complaint.tracking_id == tracking_id.strip().upper()).first()
    if not c: raise HTTPException(404, "Tracking ID not found.")
    updates = dbx.query(StatusUpdate).filter(StatusUpdate.complaint_id == c.id).order_by(StatusUpdate.created_at.asc(), StatusUpdate.id.asc()).all()
    notifications = dbx.query(Notification).filter(Notification.complaint_id == c.id).order_by(Notification.timestamp.desc()).limit(20).all()
    return {
        "tracking_id": c.tracking_id, "status": c.status, "category": c.category, "summary": c.summary,
        "district": c.district, "ward_block": c.ward_block, "lat": c.lat, "lon": c.lon, "pni_score": c.pni_score,
        "priority": c.priority, "language": c.language, "language_name": c.language_name,
        "created_at": c.created_at, "updated_at": c.updated_at, "resolved_at": c.resolved_at,
        "resolution_note": c.resolution_note, "resolution_evidence_url": "/uploads/" + c.resolution_evidence_path.split("/")[-1] if c.resolution_evidence_path else None,
        "citizen_verification": c.citizen_verification or "pending", "citizen_feedback": c.citizen_feedback,
        "reopened_count": c.reopened_count or 0, "resolution_cycle": c.resolution_cycle or 0,
        "estimated_timeline": "Completed — please verify" if c.status == "resolved" else "Issue reopened — civic team notified" if c.status == "reopened" else "Field action in progress" if c.status == "dispatched" else "Under administrative review" if c.status == "reviewed" else "Awaiting review",
        "updates": [{"status": u.status, "message": u.message, "timestamp": u.created_at} for u in updates],
        "notifications": [{"type": n.notification_type, "message": n.message, "timestamp": n.timestamp} for n in notifications],
    }


@router.post("/api/track/{tracking_id}/verify")
def verify_resolution(tracking_id: str, data: dict, dbx: Session = Depends(db)):
    c = dbx.query(Complaint).filter(Complaint.tracking_id == tracking_id.strip().upper()).first()
    if not c: raise HTTPException(404, "Tracking ID not found.")
    if c.status != "resolved": raise HTTPException(409, "Complaint is not awaiting resolution verification.")
    fixed = bool(data.get("fixed"))
    feedback = str(data.get("feedback") or "").strip()[:1000]
    now = datetime.utcnow()
    c.citizen_feedback = feedback or None; c.verified_at = now
    if fixed:
        c.citizen_verification = "confirmed"
        message = "Citizen confirmed that the reported problem has been fixed."
        dbx.add(StatusUpdate(complaint_id=c.id, status="resolved", message=message))
        dbx.add(Notification(complaint_id=c.id, notification_type="citizen_verified", message=message))
    else:
        c.citizen_verification = "rejected"; c.status = "reopened"; c.reopened_count = (c.reopened_count or 0) + 1; c.updated_at = now
        message = "Citizen reported that the problem is still present. Complaint reopened for follow-up action."
        dbx.add(StatusUpdate(complaint_id=c.id, status="reopened", message=message))
        dbx.add(Notification(complaint_id=c.id, notification_type="reopened", message=message))
        ticket = dbx.query(GovernmentTicket).filter(GovernmentTicket.complaint_id == c.id).first()
        if ticket: ticket.external_status = "OPEN"; ticket.updated_at = now
    dbx.commit(); dbx.refresh(c)
    return {"ok": True, "status": c.status, "citizen_verification": c.citizen_verification, "reopened_count": c.reopened_count or 0}


@router.get("/api/admin/intelligence/overview")
def overview(dbx: Session = Depends(db), _: None = Depends(guard)):
    complaints = dbx.query(Complaint).all(); tickets = dbx.query(GovernmentTicket).all()
    resolved = [c for c in complaints if c.resolved_at]
    verified = [c for c in complaints if c.citizen_verification in {"confirmed", "rejected"}]
    return {"complaints": len(complaints), "active": sum(c.status in ACTIVE_STATUSES for c in complaints), "critical": sum(c.priority == "CRITICAL" for c in complaints), "high": sum(c.priority == "HIGH" for c in complaints), "average_pni": round(sum(c.pni_score for c in complaints) / len(complaints), 1) if complaints else 0, "government_tickets": len(tickets), "open_tickets": sum(t.external_status != "RESOLVED" for t in tickets), "resolved": len(resolved), "verified": len(verified), "confirmed": sum(c.citizen_verification == "confirmed" for c in complaints), "reopened": sum((c.reopened_count or 0) > 0 for c in complaints)}


@router.get("/api/dashboard/hotspots")
def hotspots(dbx: Session = Depends(db)):
    complaints = dbx.query(Complaint).filter(Complaint.lat.isnot(None), Complaint.lon.isnot(None)).order_by(Complaint.created_at.asc(), Complaint.id.asc()).all()
    def distance_km(a, b):
        lat1, lon1 = math.radians(float(a.lat)), math.radians(float(a.lon)); lat2, lon2 = math.radians(float(b.lat)), math.radians(float(b.lon))
        dlat, dlon = lat2-lat1, lon2-lon1; h = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
        return 6371.0088 * 2 * math.asin(min(1.0, math.sqrt(h)))
    clusters=[]
    for c in complaints:
        best=None; best_d=None
        for cl in clusters:
            d=distance_km(c, cl["anchor"])
            if d<=2.0 and (best_d is None or d<best_d): best,best_d=cl,d
        if best is None: clusters.append({"anchor":c,"items":[c]})
        else: best["items"].append(c)
    out=[]
    for cl in clusters:
        group=cl["items"]; statuses=Counter(x.status or "new" for x in group); categories=Counter(x.category or "Other" for x in group)
        resolved_cycles=sum(x.resolution_cycle or 0 for x in group); reopened=sum(x.reopened_count or 0 for x in group)
        score=round(sum(float(x.pni_score or 0) for x in group)/len(group),1)
        out.append({
            "lat":round(sum(float(x.lat) for x in group)/len(group),6), "lon":round(sum(float(x.lon) for x in group)/len(group),6),
            "district":Counter(x.district for x in group).most_common(1)[0][0], "ward_block":Counter((x.ward_block or "") for x in group).most_common(1)[0][0] or None,
            "pni_score":score, "complaint_count":len(group), "volume_score":min(100,round(25+15*math.sqrt(len(group)),1)),
            "top_category":categories.most_common(1)[0][0], "status_counts":dict(statuses),
            "community_signal":"VERY HIGH" if len(group)>=10 else "HIGH" if len(group)>=5 else "EMERGING" if len(group)>=2 else "SINGLE REPORT",
            "recurring": bool((resolved_cycles or reopened) and len(group) >= 2),
            "recurring_reason": "Problem returned after prior resolution" if reopened else "Active complaints remain after prior resolution" if resolved_cycles and any(x.status in ACTIVE_STATUSES for x in group) else "", "resolution_cycles":resolved_cycles, "reopened_count":reopened,
            "trend_30d": sum(bool(x.created_at and x.created_at >= datetime.utcnow()-timedelta(days=30)) for x in group),
            "complaints":[{"id":x.id,"tracking_id":x.tracking_id,"category":x.category or "Other","status":x.status or "new","pni_score":round(float(x.pni_score or 0),1),"district":x.district,"ward_block":x.ward_block,"reopened_count":x.reopened_count or 0} for x in group]
        })
    return sorted(out,key=lambda x:(x["pni_score"],x["complaint_count"]),reverse=True)

@router.get("/api/admin/intelligence/dedup-groups")
def dedup_groups(dbx: Session = Depends(db), _: None = Depends(guard)):
    """Return spatial duplicate groups and their combined civic signal."""
    complaints = dbx.query(Complaint).order_by(Complaint.created_at.asc(), Complaint.id.asc()).all()
    groups = {}
    for c in complaints:
        gid = c.duplicate_group_id or f"SINGLE-{c.id}"
        groups.setdefault(gid, []).append(c)
    out = []
    for gid, items in groups.items():
        if len(items) < 2:
            continue
        master = next((x for x in items if x.is_master), items[0])
        out.append({
            "group_id": gid,
            "master_tracking_id": master.tracking_id,
            "master_complaint_id": master.id,
            "complaint_count": len(items),
            "category": Counter(x.category for x in items).most_common(1)[0][0],
            "district": Counter(x.district for x in items).most_common(1)[0][0],
            "pni_score": round(sum(float(x.pni_score or 0) for x in items) / len(items), 1),
            "statuses": dict(Counter(x.status for x in items)),
            "tracking_ids": [x.tracking_id for x in items],
        })
    return sorted(out, key=lambda x: (x["complaint_count"], x["pni_score"]), reverse=True)


@router.get("/api/admin/intelligence/predictive-risk")
def predictive_risk(dbx: Session = Depends(db), _: None = Depends(guard)):
    """Lightweight predictive hotspot risk from recent recurrence, volume and unresolved work.
    This is a transparent demo heuristic, not a trained forecasting model.
    """
    now = datetime.utcnow()
    complaints = dbx.query(Complaint).filter(Complaint.lat.isnot(None), Complaint.lon.isnot(None)).all()
    groups = {}
    for c in complaints:
        gid = c.duplicate_group_id or f"SINGLE-{c.id}"
        groups.setdefault(gid, []).append(c)
    out = []
    for gid, items in groups.items():
        recent7 = sum(1 for x in items if x.created_at and x.created_at >= now - timedelta(days=7))
        recent30 = sum(1 for x in items if x.created_at and x.created_at >= now - timedelta(days=30))
        open_count = sum(1 for x in items if x.status in ACTIVE_STATUSES)
        reopen_count = sum(int(x.reopened_count or 0) for x in items)
        recurrence = sum(int(x.resolution_cycle or 0) for x in items)
        avg_pni = sum(float(x.pni_score or 0) for x in items) / len(items)
        risk = min(100, round(\
            0.30 * avg_pni +\
            0.25 * min(100, recent7 * 20) +\
            0.15 * min(100, recent30 * 7) +\
            0.15 * min(100, open_count * 18) +\
            0.15 * min(100, (reopen_count + recurrence) * 20)\
        , 1))
        if risk < 45:
            level = "LOW"
        elif risk < 65:
            level = "WATCH"
        elif risk < 80:
            level = "HIGH"
        else:
            level = "CRITICAL"
        anchor = items[0]
        out.append({
            "group_id": gid, "tracking_id": anchor.tracking_id, "category": Counter(x.category for x in items).most_common(1)[0][0],
            "district": Counter(x.district for x in items).most_common(1)[0][0], "ward_block": Counter((x.ward_block or "") for x in items).most_common(1)[0][0],
            "lat": round(sum(float(x.lat) for x in items) / len(items), 6), "lon": round(sum(float(x.lon) for x in items) / len(items), 6),
            "risk_score": risk, "risk_level": level, "recent_7d": recent7, "recent_30d": recent30,
            "open_count": open_count, "reopened_count": reopen_count, "resolution_cycles": recurrence,
            "reason": "High recent volume/recurrence with unresolved civic demand." if risk >= 65 else "Monitor for emerging recurrence."
        })
    return sorted(out, key=lambda x: x["risk_score"], reverse=True)
