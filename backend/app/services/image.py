"""Gemini vision integration for citizen image complaints.

This module deliberately keeps the model selection in one place.  The
``image_models`` mapping is also kept as a compatibility alias because some
older local versions of JanDrishti referenced that name directly.
"""

# import json
# import re
# from typing import Any

# from google import genai
# from google.genai import types

# from ..config import settings


# # Compatibility name for older code that expected ``image_models``.
# # The configured Gemini model is preferred, with a stable fallback model.
# image_models = {
#     "primary": settings.GEMINI_IMAGE_MODEL or settings.GEMINI_MODEL,
#     "fallback": settings.GEMINI_FALLBACK_MODEL,
# }


# IMAGE_SCHEMA = {
#     "type": "object",
#     "properties": {
#         "category": {"type": "string"},
#         "subcategory": {"type": "string"},
#         "summary": {"type": "string"},
#         "severity_score": {"type": "number"},
#         "urgency_score": {"type": "number"},
#         "affected_population": {"type": "number"},
#         "vulnerability_score": {"type": "number"},
#         "confidence_score": {"type": "number"},
#         "recommended_action": {"type": "string"},
#     },
#     "required": [
#         "category",
#         "subcategory",
#         "summary",
#         "severity_score",
#         "urgency_score",
#         "affected_population",
#         "vulnerability_score",
#         "confidence_score",
#         "recommended_action",
#     ],
# }


# PROMPT = """
# You are JanDrishti AI, an Indian civic complaint vision assistant.
# Inspect the uploaded image and identify the visible public/civic problem.
# Possible categories include Roads, Water, Drainage, Garbage, Street Lighting,
# Electricity, Sanitation, or Other.

# Return ONLY the requested structured JSON.
# Do not invent an address, person, date, cause, or fact that cannot reasonably be
# seen or inferred from the image. If something is uncertain, lower confidence.
# Scores must be: severity 0-100, urgency 0-5, affected_population 0-100,
# vulnerability_score 0-100, confidence_score 0-100.

# Citizen hint: {hint}
# """


# def _clean_json(text: str) -> dict[str, Any]:
#     """Parse Gemini JSON even if a model accidentally wraps it in code fences."""
#     text = (text or "").strip()
#     if not text:
#         raise RuntimeError("Gemini returned an empty image analysis response.")

#     try:
#         return json.loads(text)
#     except json.JSONDecodeError:
#         match = re.search(r"\{.*\}", text, flags=re.DOTALL)
#         if not match:
#             raise RuntimeError("Gemini returned invalid JSON for image analysis.")
#         try:
#             return json.loads(match.group(0))
#         except json.JSONDecodeError as exc:
#             raise RuntimeError("Gemini returned invalid JSON for image analysis.") from exc


# def _normalise(data: dict[str, Any]) -> dict[str, Any]:
#     """Keep the API contract stable and clamp model-generated scores."""
#     def number(name: str, default: float, low: float, high: float) -> float:
#         try:
#             value = float(data.get(name, default))
#         except (TypeError, ValueError):
#             value = default
#         return max(low, min(high, value))

#     result = {
#         "category": str(data.get("category") or "Other").strip(),
#         "subcategory": str(data.get("subcategory") or "General Issue").strip(),
#         "summary": str(data.get("summary") or "Civic issue detected from uploaded image.").strip(),
#         "severity_score": number("severity_score", 50, 0, 100),
#         "urgency_score": number("urgency_score", 3, 0, 5),
#         "affected_population": number("affected_population", 50, 0, 100),
#         "vulnerability_score": number("vulnerability_score", 50, 0, 100),
#         "confidence_score": number("confidence_score", 60, 0, 100),
#         "recommended_action": str(
#             data.get("recommended_action")
#             or "Inspect the reported location and initiate the relevant civic response."
#         ).strip(),
#     }

#     # Keep PNI/priority calculation identical to text complaints.
#     result["pni_score"] = round(
#         0.25 * result["severity_score"]
#         + 0.25 * (result["urgency_score"] * 20)
#         + 0.20 * result["affected_population"]
#         + 0.20 * result["vulnerability_score"]
#         + 0.10 * result["confidence_score"],
#         1,
#     )
#     result["priority"] = (
#         "CRITICAL" if result["pni_score"] >= 75
#         else "HIGH" if result["pni_score"] >= 50
#         else "MEDIUM"
#     )
#     return result


# def _generate(client, model: str, image_bytes: bytes, mime_type: str, hint: str):
#     response = client.models.generate_content(
#         model=model,
#         contents=[
#             types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
#             PROMPT.format(hint=hint or "None provided."),
#         ],
#         config=types.GenerateContentConfig(
#             response_mime_type="application/json",
#             response_schema=IMAGE_SCHEMA,
#             temperature=0.1,
#         ),
#     )
#     return _clean_json(getattr(response, "text", ""))


# def analyze_image(image_bytes: bytes, mime_type: str = "image/jpeg", hint: str = "") -> dict[str, Any]:
#     """Analyze an uploaded image and return structured civic-problem data."""
#     if not settings.GEMINI_API_KEY:
#         raise RuntimeError("GEMINI_API_KEY is not configured for image analysis.")
#     if not image_bytes:
#         raise RuntimeError("The uploaded image is empty.")
#     if not mime_type.startswith("image/"):
#         raise RuntimeError("Unsupported image MIME type. Please upload JPG, PNG or WEBP.")

#     client = genai.Client(api_key=settings.GEMINI_API_KEY)
#     errors = []
#     models_to_try = []
#     for model in (image_models.get("primary"), image_models.get("fallback")):
#         if model and model not in models_to_try:
#             models_to_try.append(model)

#     for model in models_to_try:
#         try:
#             return _normalise(_generate(client, model, image_bytes, mime_type, hint))
#         except Exception as exc:
#             errors.append(f"{model}: {exc}")

#     raise RuntimeError("Image analysis failed. " + " | ".join(errors))


# RESOLUTION_SCHEMA = {
#     "type": "object",
#     "properties": {
#         "resolved": {"type": "boolean"},
#         "confidence_score": {"type": "number"},
#         "summary": {"type": "string"},
#         "remaining_issue": {"type": "string"},
#     },
#     "required": ["resolved", "confidence_score", "summary", "remaining_issue"],
# }

# def compare_resolution(before_bytes: bytes, before_mime: str, after_bytes: bytes, after_mime: str) -> dict[str, Any]:
#     """Compare before/after civic evidence with Gemini vision."""
#     if not settings.GEMINI_API_KEY:
#         raise RuntimeError("GEMINI_API_KEY is not configured for resolution verification.")
#     client = genai.Client(api_key=settings.GEMINI_API_KEY)
#     prompt = """You are verifying a civic repair. The first image is BEFORE and the second is AFTER. Compare only visible evidence. Decide whether the reported civic issue appears resolved. Do not invent facts. Return JSON with resolved boolean, confidence_score 0-100, summary, and remaining_issue.
# """
#     errors=[]
#     for model in [image_models.get("primary"), image_models.get("fallback")]:
#         if not model or model in [e.split(":",1)[0] for e in errors]:
#             continue
#         try:
#             response=client.models.generate_content(model=model, contents=[
#                 "BEFORE IMAGE", types.Part.from_bytes(data=before_bytes,mime_type=before_mime),
#                 "AFTER IMAGE", types.Part.from_bytes(data=after_bytes,mime_type=after_mime), prompt
#             ], config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=RESOLUTION_SCHEMA, temperature=0.1))
#             result=_clean_json(getattr(response,"text",""))
#             try: score=max(0,min(100,float(result.get("confidence_score",50))))
#             except (TypeError,ValueError): score=50
#             return {"resolved":bool(result.get("resolved")),"confidence_score":round(score,1),"summary":str(result.get("summary") or "Before/after comparison completed."),"remaining_issue":str(result.get("remaining_issue") or "None visible.")}
#         except Exception as exc: errors.append(f"{model}: {exc}")
#     raise RuntimeError("Before/after AI comparison failed. " + " | ".join(errors))


import json
import re
import time
from typing import Any

from google import genai
from google.genai import types

from ..config import settings


# Compatibility name for older code that expected ``image_models``.
# The configured Gemini model is preferred, with a stable fallback model.
image_models = {
    "primary": settings.GEMINI_IMAGE_MODEL or settings.GEMINI_MODEL,
    "fallback": settings.GEMINI_FALLBACK_MODEL,
}


IMAGE_SCHEMA = {
    "type": "object",
    "properties": {
        "category": {"type": "string"},
        "subcategory": {"type": "string"},
        "summary": {"type": "string"},
        "severity_score": {"type": "number"},
        "urgency_score": {"type": "number"},
        "affected_population": {"type": "number"},
        "vulnerability_score": {"type": "number"},
        "confidence_score": {"type": "number"},
        "recommended_action": {"type": "string"},
    },
    "required": [
        "category",
        "subcategory",
        "summary",
        "severity_score",
        "urgency_score",
        "affected_population",
        "vulnerability_score",
        "confidence_score",
        "recommended_action",
    ],
}


PROMPT = """
You are JanDrishti AI, an Indian civic complaint vision assistant.
Inspect the uploaded image and identify the visible public/civic problem.
Possible categories include Roads, Water, Drainage, Garbage, Street Lighting,
Electricity, Sanitation, or Other.

Return ONLY the requested structured JSON.
Do not invent an address, person, date, cause, or fact that cannot reasonably be
seen or inferred from the image. If something is uncertain, lower confidence.
Scores must be: severity 0-100, urgency 0-5, affected_population 0-100,
vulnerability_score 0-100, confidence_score 0-100.

Citizen hint: {hint}
"""


def _clean_json(text: str) -> dict[str, Any]:
    """Parse Gemini JSON even if a model accidentally wraps it in code fences."""
    text = (text or "").strip()
    if not text:
        raise RuntimeError("Gemini returned an empty image analysis response.")

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            raise RuntimeError("Gemini returned invalid JSON for image analysis.")
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise RuntimeError("Gemini returned invalid JSON for image analysis.") from exc


def _normalise(data: dict[str, Any]) -> dict[str, Any]:
    """Keep the API contract stable and clamp model-generated scores."""
    def number(name: str, default: float, low: float, high: float) -> float:
        try:
            value = float(data.get(name, default))
        except (TypeError, ValueError):
            value = default
        return max(low, min(high, value))

    result = {
        "category": str(data.get("category") or "Other").strip(),
        "subcategory": str(data.get("subcategory") or "General Issue").strip(),
        "summary": str(data.get("summary") or "Civic issue detected from uploaded image.").strip(),
        "severity_score": number("severity_score", 50, 0, 100),
        "urgency_score": number("urgency_score", 3, 0, 5),
        "affected_population": number("affected_population", 50, 0, 100),
        "vulnerability_score": number("vulnerability_score", 50, 0, 100),
        "confidence_score": number("confidence_score", 60, 0, 100),
        "recommended_action": str(
            data.get("recommended_action")
            or "Inspect the reported location and initiate the relevant civic response."
        ).strip(),
    }

    # Keep PNI/priority calculation identical to text complaints.
    result["pni_score"] = round(
        0.25 * result["severity_score"]
        + 0.25 * (result["urgency_score"] * 20)
        + 0.20 * result["affected_population"]
        + 0.20 * result["vulnerability_score"]
        + 0.10 * result["confidence_score"],
        1,
    )
    result["priority"] = (
        "CRITICAL" if result["pni_score"] >= 75
        else "HIGH" if result["pni_score"] >= 50
        else "MEDIUM"
    )
    return result


def _generate(client, model: str, image_bytes: bytes, mime_type: str, hint: str):
    last_exc = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=model,
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                    PROMPT.format(hint=hint or "None provided."),
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=IMAGE_SCHEMA,
                    temperature=0.1,
                ),
            )
            return _clean_json(getattr(response, "text", ""))
        except Exception as exc:
            last_exc = exc
            # Gemini 503s are commonly transient capacity spikes.
            if "503" not in str(exc) and "UNAVAILABLE" not in str(exc).upper():
                raise
            if attempt < 2:
                time.sleep(1.5 * (attempt + 1))
    raise last_exc


def analyze_image(image_bytes: bytes, mime_type: str = "image/jpeg", hint: str = "") -> dict[str, Any]:
    """Analyze an uploaded image and return structured civic-problem data."""
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured for image analysis.")
    if not image_bytes:
        raise RuntimeError("The uploaded image is empty.")
    if not mime_type.startswith("image/"):
        raise RuntimeError("Unsupported image MIME type. Please upload JPG, PNG or WEBP.")

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    errors = []
    models_to_try = []
    for model in (image_models.get("primary"), image_models.get("fallback")):
        if model and model not in models_to_try:
            models_to_try.append(model)

    for model in models_to_try:
        try:
            return _normalise(_generate(client, model, image_bytes, mime_type, hint))
        except Exception as exc:
            errors.append(f"{model}: {exc}")

    raise RuntimeError("Image analysis failed. " + " | ".join(errors))


RESOLUTION_SCHEMA = {
    "type": "object",
    "properties": {
        "resolved": {"type": "boolean"},
        "confidence_score": {"type": "number"},
        "summary": {"type": "string"},
        "remaining_issue": {"type": "string"},
    },
    "required": ["resolved", "confidence_score", "summary", "remaining_issue"],
}

def compare_resolution(before_bytes: bytes, before_mime: str, after_bytes: bytes, after_mime: str) -> dict[str, Any]:
    """Compare before/after civic evidence with Gemini vision."""
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured for resolution verification.")
    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    prompt = """You are verifying a civic repair. The first image is BEFORE and the second is AFTER. Compare only visible evidence. Decide whether the reported civic issue appears resolved. Do not invent facts. Return JSON with resolved boolean, confidence_score 0-100, summary, and remaining_issue.
"""
    errors=[]
    for model in [image_models.get("primary"), image_models.get("fallback")]:
        if not model or model in [e.split(":",1)[0] for e in errors]:
            continue
        try:
            response=client.models.generate_content(model=model, contents=[
                "BEFORE IMAGE", types.Part.from_bytes(data=before_bytes,mime_type=before_mime),
                "AFTER IMAGE", types.Part.from_bytes(data=after_bytes,mime_type=after_mime), prompt
            ], config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=RESOLUTION_SCHEMA, temperature=0.1))
            result=_clean_json(getattr(response,"text",""))
            try: score=max(0,min(100,float(result.get("confidence_score",50))))
            except (TypeError,ValueError): score=50
            return {"resolved":bool(result.get("resolved")),"confidence_score":round(score,1),"summary":str(result.get("summary") or "Before/after comparison completed."),"remaining_issue":str(result.get("remaining_issue") or "None visible.")}
        except Exception as exc: errors.append(f"{model}: {exc}")
    raise RuntimeError("Before/after AI comparison failed. " + " | ".join(errors))
