# import json
# import subprocess
# import tempfile
# import uuid
# from pathlib import Path

# from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
# from sqlalchemy.orm import Session

# from ..ai import analyze, transcribe_audio
# from ..config import settings
# from ..db import db
# from ..models import Complaint, DecisionInsight, Notification, StatusUpdate
# from ..services.bhashini import LANGS, bhashini
# from ..services.context import get_context
# from ..services.government import create_ticket
# from ..services.intelligence import enrich_complaint
# from ..services.language import detect_language, normalize
# from ..services.recommendations import recommend

# router = APIRouter()


# def tracking():
#     return "JD-" + uuid.uuid4().hex[:8].upper()


# def save_upload(data, suffix):
#     directory = Path(settings.UPLOAD_DIR)
#     directory.mkdir(parents=True, exist_ok=True)
#     destination = directory / f"{uuid.uuid4().hex}{suffix}"
#     destination.write_bytes(data)
#     return str(destination)


# def create(dbx, original, lang, district, ward, lat, lon, phone, email, channel, audio=None, image=None, ai_override=None):
#     translated = normalize(original, lang)
#     ai = ai_override or analyze(translated)
#     complaint = Complaint(
#         tracking_id=tracking(), text=translated, original_text=original,
#         translated_text=translated, language=lang, language_name=LANGS.get(lang, lang),
#         district=district, ward_block=ward, lat=lat, lon=lon,
#         client_phone=phone, client_email=email, input_channel=channel,
#         category=ai["category"], subcategory=ai["subcategory"],
#         summary=ai.get("summary", translated[:220]), translated_summary=translated,
#         severity_score=ai["severity_score"], urgency_score=ai["urgency_score"],
#         affected_population=ai["affected_population"], vulnerability_score=ai["vulnerability_score"],
#         confidence_score=ai["confidence_score"], pni_score=ai["pni_score"],
#         priority=ai["priority"], audio_path=audio,
#     )
#     dbx.add(complaint)
#     dbx.flush()

#     insight = enrich_complaint(dbx, complaint, ai, source_image_path=image)

#     dbx.add(StatusUpdate(
#         complaint_id=complaint.id,
#         status="new",
#         message="Complaint received, analyzed and prioritized for administrative review.",
#     ))
#     dbx.add(Notification(
#         complaint_id=complaint.id,
#         notification_type="received",
#         message=f"Complaint {complaint.tracking_id} received and assigned PNI {complaint.pni_score}.",
#     ))
#     dbx.commit()
#     dbx.refresh(complaint)

#     return complaint, ai, insight


# def complaint_payload(c, ai=None, insight=None, transcript=None, government_ticket=None):
#     ai = ai or {}
#     insight = insight or DecisionInsight()
#     return {
#         "complaint": {
#             "id": c.id,
#             "tracking_id": c.tracking_id,
#             "text": c.text,
#             "original_text": c.original_text,
#             "translated_text": c.translated_text,
#             "language": c.language,
#             "language_name": c.language_name,
#             "district": c.district,
#             "ward_block": c.ward_block,
#             "lat": c.lat,
#             "lon": c.lon,
#             "client_phone": c.client_phone,
#             "client_email": c.client_email,
#             "input_channel": c.input_channel,
#             "category": c.category,
#             "subcategory": c.subcategory,
#             "summary": c.summary,
#             "severity_score": c.severity_score,
#             "urgency_score": c.urgency_score,
#             "affected_population": c.affected_population,
#             "vulnerability_score": c.vulnerability_score,
#             "confidence_score": c.confidence_score,
#             "pni_score": c.pni_score,
#             "priority": c.priority,
#             "status": c.status,
#             "active_scheme": c.active_scheme,
#             "audio_path": c.audio_path,
#         },
#         "transcript": transcript or c.original_text,
#         "ai_extraction": {
#             "category": ai.get("category", c.category),
#             "subcategory": ai.get("subcategory", c.subcategory),
#             "summary": ai.get("summary", c.summary),
#             "severity_score": ai.get("severity_score", c.severity_score),
#             "urgency_score": ai.get("urgency_score", c.urgency_score),
#             "affected_population": ai.get("affected_population", c.affected_population),
#             "vulnerability_score": ai.get("vulnerability_score", c.vulnerability_score),
#             "confidence_score": ai.get("confidence_score", c.confidence_score),
#             "recommended_action": ai.get("recommended_action", insight.recommended_action),
#             "pni_score": ai.get("pni_score", insight.base_pni),
#             "priority": ai.get("priority", c.priority),
#         },
#         "decision_support": {
#             "base_pni": insight.base_pni,
#             "cluster_volume_score": insight.cluster_volume_score,
#             "deprivation_score": insight.deprivation_score,
#             "population_density_score": insight.population_density_score,
#             "infrastructure_deficit_score": insight.infrastructure_deficit_score,
#             "context_vulnerability_score": insight.context_vulnerability_score,
#             "enhanced_pni": insight.enhanced_pni,
#             "project_recommendation": insight.project_recommendation,
#             "responsible_department": insight.responsible_department,
#             "recommended_action": insight.recommended_action,
#             "active_scheme": insight.active_scheme,
#             "reasoning": insight.reasoning,
#             "context_source": insight.context_source,
#         },
#         "government_ticket": government_ticket,
#         "cluster_pni_score": c.pni_score,
#     }


# @router.post("/api/ingest/text")
# def text(data: dict, dbx: Session = Depends(db)):
#     if not data.get("text"):
#         raise HTTPException(400, "Text is required")
#     required = ["district", "lat", "lon"]
#     if any(data.get(k) in (None, "") for k in required):
#         raise HTTPException(400, "district, lat and lon are required")
#     lang = detect_language(data["text"], data.get("language", "auto"))
#     c, ai, insight = create(
#         dbx, data["text"], lang, data["district"], data.get("ward_block"),
#         float(data["lat"]), float(data["lon"]), data.get("client_phone"),
#         data.get("client_email"), "text"
#     )
#     return complaint_payload(c, ai, insight, transcript=data["text"])


# @router.post("/api/ingest/voice")
# async def voice(
#     file: UploadFile = File(...), district: str = Form(...), ward_block: str = Form(""),
#     lat: float = Form(...), lon: float = Form(...), client_phone: str = Form(""),
#     client_email: str = Form(""), language: str = Form("auto"),
#     transcript_fallback: str = Form(""), dbx: Session = Depends(db)
# ):
#     data = await file.read()
#     if len(data) > settings.MAX_UPLOAD_MB * 1024 * 1024:
#         raise HTTPException(413, "Audio file too large")

#     path = save_upload(data, ".webm")
#     transcript = None
#     detected = language

#     # Bhashini path is retained when configured; ffmpeg is optional for Gemini-only mode.
#     if language != "auto" and bhashini.enabled():
#         try:
#             with tempfile.NamedTemporaryFile(suffix=".webm") as src, tempfile.NamedTemporaryFile(suffix=".flac") as out:
#                 src.write(data)
#                 src.flush()
#                 subprocess.run(
#                     ["ffmpeg", "-y", "-i", src.name, "-ar", "16000", "-ac", "1", "-c:a", "flac", out.name],
#                     check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
#                 )
#                 transcript = bhashini.asr(Path(out.name).read_bytes(), language)
#         except Exception as exc:
#             print("Bhashini ASR unavailable; using Gemini:", exc)

#     if not transcript:
#         try:
#             result = transcribe_audio(data, file.content_type or "audio/webm")
#             transcript = result["transcript"]
#             if language == "auto":
#                 detected = result.get("language", "en")
#         except Exception as exc:
#             print("Gemini audio transcription failed:", exc)

#     if not transcript and transcript_fallback.strip():
#         transcript = transcript_fallback.strip()

#     if not transcript:
#         raise HTTPException(422, "Could not transcribe the voice recording. Please try again.")

#     detected = detect_language(transcript, detected)
#     c, ai, insight = create(
#         dbx, transcript, detected, district, ward_block, lat, lon,
#         client_phone, client_email, "voice", audio=path
#     )
#     return complaint_payload(c, ai, insight, transcript=transcript)


# @router.post("/api/ingest/image")
# async def image(
#     file: UploadFile = File(...), district: str = Form(...), ward_block: str = Form(""),
#     lat: float = Form(...), lon: float = Form(...), client_phone: str = Form(""),
#     client_email: str = Form(""), hint: str = Form(""), dbx: Session = Depends(db)
# ):
#     """Image complaint endpoint for the Image channel in the architecture."""
#     from ..services.image import analyze_image

#     data = await file.read()
#     if len(data) > settings.MAX_UPLOAD_MB * 1024 * 1024:
#         raise HTTPException(413, "Image file too large")
#     mime = file.content_type or "image/jpeg"
#     if not mime.startswith("image/"):
#         raise HTTPException(400, "Please upload an image file")

#     path = save_upload(data, Path(file.filename or "image.jpg").suffix or ".jpg")
#     try:
#         ai = analyze_image(data, mime, hint)
#     except Exception as exc:
#         raise HTTPException(422, str(exc))

#     # Image analysis has no speech transcript; use the AI summary as the persisted text.
#     summary = ai.get("summary") or hint or "Civic issue detected from uploaded image."
#     lang = "en"
#     c, _, insight = create(
#         dbx, summary, lang, district, ward_block, lat, lon,
#         client_phone, client_email, "image", image=path, ai_override=ai
#     )
#     return complaint_payload(c, ai, insight)


import json
import subprocess
import tempfile
import math
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..ai import analyze, transcribe_audio
from ..config import settings
from ..db import db
from ..models import Complaint, DecisionInsight, Notification, StatusUpdate
from ..services.bhashini import LANGS, bhashini
from ..services.context import get_context
from ..services.government import create_ticket
from ..services.intelligence import enrich_complaint
from ..services.language import detect_language, normalize
from ..services.recommendations import recommend

router = APIRouter()


def tracking():
    return "JD-" + uuid.uuid4().hex[:8].upper()


def save_upload(data, suffix):
    directory = Path(settings.UPLOAD_DIR)
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / f"{uuid.uuid4().hex}{suffix}"
    destination.write_bytes(data)
    return str(destination)


def create(dbx, original, lang, district, ward, lat, lon, phone, email, channel, audio=None, image=None, ai_override=None):
    translated = normalize(original, lang)
    ai = ai_override or analyze(translated)
    complaint = Complaint(
        tracking_id=tracking(), text=translated, original_text=original,
        translated_text=translated, language=lang, language_name=LANGS.get(lang, lang),
        district=district, ward_block=ward, lat=lat, lon=lon,
        client_phone=phone, client_email=email, input_channel=channel,
        category=ai["category"], subcategory=ai["subcategory"],
        summary=ai.get("summary", translated[:220]), translated_summary=translated,
        severity_score=ai["severity_score"], urgency_score=ai["urgency_score"],
        affected_population=ai["affected_population"], vulnerability_score=ai["vulnerability_score"],
        confidence_score=ai["confidence_score"], pni_score=ai["pni_score"],
        priority=ai["priority"], audio_path=audio,
    )
    dbx.add(complaint)
    dbx.flush()

    # Spatial deduplication: reports in the same physical area and category
    # are grouped so authorities can see one civic issue with multiple signals.
    candidates = dbx.query(Complaint).filter(
        Complaint.id != complaint.id,
        Complaint.category == complaint.category,
        Complaint.lat.between(float(lat) - 0.006, float(lat) + 0.006),
        Complaint.lon.between(float(lon) - 0.007, float(lon) + 0.007),
    ).order_by(Complaint.created_at.asc(), Complaint.id.asc()).all()
    master = None
    for candidate in candidates:
        try:
            dlat = (float(candidate.lat) - float(lat)) * 111.0
            dlon = (float(candidate.lon) - float(lon)) * 111.0 * math.cos(math.radians(float(lat)))
            if math.sqrt(dlat * dlat + dlon * dlon) <= 0.5:
                master = candidate
                break
        except Exception:
            continue
    if master:
        root_id = master.master_complaint_id or master.id
        complaint.master_complaint_id = root_id
        complaint.duplicate_group_id = master.duplicate_group_id or f"DUP-{root_id}"
        complaint.is_master = 0
        if not master.duplicate_group_id:
            master.duplicate_group_id = f"DUP-{root_id}"
            master.is_master = 1
    else:
        complaint.master_complaint_id = complaint.id
        complaint.duplicate_group_id = f"DUP-{complaint.id}"
        complaint.is_master = 1

    insight = enrich_complaint(dbx, complaint, ai, source_image_path=image)

    dbx.add(StatusUpdate(
        complaint_id=complaint.id,
        status="new",
        message="Complaint received, analyzed and prioritized for administrative review.",
    ))
    dbx.add(Notification(
        complaint_id=complaint.id,
        notification_type="received",
        message=f"Complaint {complaint.tracking_id} received and assigned PNI {complaint.pni_score}.",
    ))
    dbx.commit()
    dbx.refresh(complaint)

    return complaint, ai, insight


def complaint_payload(c, ai=None, insight=None, transcript=None, government_ticket=None):
    ai = ai or {}
    insight = insight or DecisionInsight()
    return {
        "complaint": {
            "id": c.id,
            "tracking_id": c.tracking_id,
            "text": c.text,
            "original_text": c.original_text,
            "translated_text": c.translated_text,
            "language": c.language,
            "language_name": c.language_name,
            "district": c.district,
            "ward_block": c.ward_block,
            "lat": c.lat,
            "lon": c.lon,
            "client_phone": c.client_phone,
            "client_email": c.client_email,
            "input_channel": c.input_channel,
            "category": c.category,
            "subcategory": c.subcategory,
            "summary": c.summary,
            "severity_score": c.severity_score,
            "urgency_score": c.urgency_score,
            "affected_population": c.affected_population,
            "vulnerability_score": c.vulnerability_score,
            "confidence_score": c.confidence_score,
            "pni_score": c.pni_score,
            "priority": c.priority,
            "status": c.status,
            "master_complaint_id": c.master_complaint_id,
            "duplicate_group_id": c.duplicate_group_id,
            "is_master": bool(c.is_master),
            "active_scheme": c.active_scheme,
            "audio_path": c.audio_path,
            "image_url": ("/uploads/" + Path(insight.source_image_path).name) if insight.source_image_path else None,
        },
        "transcript": transcript or c.original_text,
        "ai_extraction": {
            "category": ai.get("category", c.category),
            "subcategory": ai.get("subcategory", c.subcategory),
            "summary": ai.get("summary", c.summary),
            "severity_score": ai.get("severity_score", c.severity_score),
            "urgency_score": ai.get("urgency_score", c.urgency_score),
            "affected_population": ai.get("affected_population", c.affected_population),
            "vulnerability_score": ai.get("vulnerability_score", c.vulnerability_score),
            "confidence_score": ai.get("confidence_score", c.confidence_score),
            "recommended_action": ai.get("recommended_action", insight.recommended_action),
            "pni_score": ai.get("pni_score", insight.base_pni),
            "priority": ai.get("priority", c.priority),
        },
        "decision_support": {
            "base_pni": insight.base_pni,
            "cluster_volume_score": insight.cluster_volume_score,
            "deprivation_score": insight.deprivation_score,
            "population_density_score": insight.population_density_score,
            "infrastructure_deficit_score": insight.infrastructure_deficit_score,
            "context_vulnerability_score": insight.context_vulnerability_score,
            "enhanced_pni": insight.enhanced_pni,
            "project_recommendation": insight.project_recommendation,
            "responsible_department": insight.responsible_department,
            "recommended_action": insight.recommended_action,
            "active_scheme": insight.active_scheme,
            "reasoning": insight.reasoning,
            "context_source": insight.context_source,
        },
        "government_ticket": government_ticket,
        "cluster_pni_score": c.pni_score,
    }


@router.post("/api/ingest/text")
def text(data: dict, dbx: Session = Depends(db)):
    if not data.get("text"):
        raise HTTPException(400, "Text is required")
    required = ["district", "lat", "lon"]
    if any(data.get(k) in (None, "") for k in required):
        raise HTTPException(400, "district, lat and lon are required")
    lang = detect_language(data["text"], data.get("language", "auto"))
    c, ai, insight = create(
        dbx, data["text"], lang, data["district"], data.get("ward_block"),
        float(data["lat"]), float(data["lon"]), data.get("client_phone"),
        data.get("client_email"), "text"
    )
    return complaint_payload(c, ai, insight, transcript=data["text"])


@router.post("/api/ingest/voice")
async def voice(
    file: UploadFile = File(...), district: str = Form(...), ward_block: str = Form(""),
    lat: float = Form(...), lon: float = Form(...), client_phone: str = Form(""),
    client_email: str = Form(""), language: str = Form("auto"),
    transcript_fallback: str = Form(""), dbx: Session = Depends(db)
):
    data = await file.read()
    if len(data) > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, "Audio file too large")

    path = save_upload(data, ".webm")
    transcript = None
    detected = language

    # Bhashini path is retained when configured; ffmpeg is optional for Gemini-only mode.
    if language != "auto" and bhashini.enabled():
        try:
            with tempfile.NamedTemporaryFile(suffix=".webm") as src, tempfile.NamedTemporaryFile(suffix=".flac") as out:
                src.write(data)
                src.flush()
                subprocess.run(
                    ["ffmpeg", "-y", "-i", src.name, "-ar", "16000", "-ac", "1", "-c:a", "flac", out.name],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                transcript = bhashini.asr(Path(out.name).read_bytes(), language)
        except Exception as exc:
            print("Bhashini ASR unavailable; using Gemini:", exc)

    if not transcript:
        try:
            result = transcribe_audio(data, file.content_type or "audio/webm")
            transcript = result["transcript"]
            if language == "auto":
                detected = result.get("language", "en")
        except Exception as exc:
            print("Gemini audio transcription failed:", exc)

    if not transcript and transcript_fallback.strip():
        transcript = transcript_fallback.strip()

    if not transcript:
        raise HTTPException(422, "Could not transcribe the voice recording. Please try again.")

    detected = detect_language(transcript, detected)
    c, ai, insight = create(
        dbx, transcript, detected, district, ward_block, lat, lon,
        client_phone, client_email, "voice", audio=path
    )
    return complaint_payload(c, ai, insight, transcript=transcript)


@router.post("/api/ingest/image")
async def image(
    file: UploadFile = File(...), district: str = Form(...), ward_block: str = Form(""),
    lat: float = Form(...), lon: float = Form(...), client_phone: str = Form(""),
    client_email: str = Form(""), hint: str = Form(""), dbx: Session = Depends(db)
):
    """Image complaint endpoint for the Image channel in the architecture."""
    from ..services.image import analyze_image

    data = await file.read()
    if len(data) > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, "Image file too large")
    mime = (file.content_type or "").lower().strip()
    allowed_mimes = {"image/jpeg", "image/png", "image/webp", "image/gif", "image/bmp"}
    if mime not in allowed_mimes:
        raise HTTPException(400, "Please upload a JPG, PNG, WEBP, GIF or BMP image.")
    if not data:
        raise HTTPException(400, "The uploaded image is empty.")

    suffix_by_mime = {
        "image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp",
        "image/gif": ".gif", "image/bmp": ".bmp",
    }
    path = save_upload(data, suffix_by_mime[mime])
    try:
        ai = analyze_image(data, mime, hint)
    except Exception as exc:
        # Keep the original upload on disk for diagnostics, but do not create
        # a half-created complaint when AI analysis fails.
        raise HTTPException(422, str(exc))

    # Image analysis has no speech transcript; use the AI summary as the persisted text.
    summary = ai.get("summary") or hint or "Civic issue detected from uploaded image."
    lang = "en"
    c, _, insight = create(
        dbx, summary, lang, district, ward_block, lat, lon,
        client_phone, client_email, "image", image=path, ai_override=ai
    )
    return complaint_payload(c, ai, insight)


