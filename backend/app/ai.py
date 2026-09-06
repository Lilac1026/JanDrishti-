import json
import re
from .config import settings

# KEYWORDS = {
#     "Drainage": (r"drain|flood|sewer|waterlogging|नाला|बाढ़|जलभराव|નાળું", "Drainage/flooding", 84, 4.5, 78, 72),
#     "Water": (r"water|pipeline|leak|tap|पानी|पाइप|पाणी|પાણી", "Water leakage", 72, 4.0, 70, 62),
#     "Roads": (r"pothole|road|street|traffic|गड्ढा|सड़क|रस्ता|રસ્તો", "Potholes", 82, 4.4, 75, 68),
#     "Garbage": (r"garbage|waste|trash|dump|कचरा|कूड़ा|કચરો", "Garbage accumulation", 48, 3.0, 65, 50),
#     "Street Lighting": (r"light|dark|streetlight|lamp|अंधेरा|लाइट|दिवा", "Broken streetlight", 78, 4.0, 62, 70),
#     "Electricity": (r"electric|power|transformer|wire|बिजली|तार|वीज", "Electricity issue", 86, 4.5, 72, 68),
#     "Sanitation": (r"toilet|sewage|sanitation|सीवर|शौचालय", "Sanitation", 68, 3.8, 64, 60),
# }

KEYWORDS = {
    "Drainage": (
        r"\b(drain|drainage|flood|flooding|sewer|waterlogging|"
        r"nala|naala|nal[aā]|baadh|badh|baad|jalbharav|jalbhar|"
        r"नाला|बाढ़|जलभराव|નાળું)\b",
        "Drainage/flooding", 84, 4.5, 78, 72
    ),

    "Water": (
        r"\b(water|paani|pani|paanee|paany|"
        r"pipeline|pipe|leak|leakage|tap|nal|naal|"
        r"jal|jaldhara|pani ki supply|water supply|"
        r"पानी|पाणी|जल|नल|पाइप|पાણી)\b",
        "Water issue", 72, 4.0, 70, 62
    ),

    "Roads": (
        r"\b(pothole|potholes|road|roads|street|traffic|"
        r"gaddha|gaddhe|sadak|raasta|rasta|road kharab|"
        r"गड्ढा|गड्ढे|सड़क|रस्ता|રસ્તો)\b",
        "Potholes/Road issue", 82, 4.4, 75, 68
    ),

    "Garbage": (
        r"\b(garbage|waste|trash|dump|dumping|kooda|kuda|kachra|"
        r"kacharaa|kuḍā|कचरा|कूड़ा|કચરો)\b",
        "Garbage accumulation", 48, 3.0, 65, 50
    ),

    "Street Lighting": (
        r"\b(light|lights|dark|darkness|streetlight|street light|"
        r"lamp|bulb|andhera|andhera hai|अंधेरा|लाइट|दिवा)\b",
        "Broken streetlight", 78, 4.0, 62, 70
    ),

    "Electricity": (
        r"\b(electric|electricity|power|powercut|power cut|"
        r"transformer|wire|bijli|bijalee|current|"
        r"बिजली|बिजली कटौती|तार|वीज)\b",
        "Electricity issue", 86, 4.5, 72, 68
    ),

    "Sanitation": (
        r"\b(toilet|sewage|sewerage|sanitation|gutter|"
        r"shauchalaya|shauchalay|सीवर|शौचालय)\b",
        "Sanitation", 68, 3.8, 64, 60
    ),
}

def calculate_pni(severity, urgency, population, vulnerability, confidence):
    return round(
        0.25 * float(severity)
        + 0.25 * (float(urgency) * 20)
        + 0.20 * float(population)
        + 0.20 * float(vulnerability)
        + 0.10 * float(confidence),
        1,
    )


def priority_from_pni(pni):
    return "CRITICAL" if pni >= 75 else "HIGH" if pni >= 50 else "MEDIUM"


def fallback(text):
    cat, sub, sev, urg, pop, vul = "Other", "General Issue", 50, 3, 50, 45
    for k, (pattern, subcategory, severity, urgency, population, vulnerability) in KEYWORDS.items():
        if re.search(pattern, text.lower()):
            cat, sub, sev, urg, pop, vul = k, subcategory, severity, urgency, population, vulnerability
            break
    conf = 92
    pni = calculate_pni(sev, urg, pop, vul, conf)
    return {
        "category": cat,
        "subcategory": sub,
        "summary": text[:220],
        "severity_score": sev,
        "urgency_score": urg,
        "affected_population": pop,
        "vulnerability_score": vul,
        "confidence_score": conf,
        "pni_score": pni,
        "priority": priority_from_pni(pni),
        "recommended_action": "Inspect the reported location and initiate the relevant civic response.",
    }


def analyze(text):
    if not settings.GEMINI_API_KEY:
        return fallback(text)
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        schema = {
            "type": "OBJECT",
            "properties": {
                "category": {"type": "STRING"},
                "subcategory": {"type": "STRING"},
                "summary": {"type": "STRING"},
                "severity_score": {"type": "NUMBER"},
                "urgency_score": {"type": "NUMBER"},
                "affected_population": {"type": "NUMBER"},
                "vulnerability_score": {"type": "NUMBER"},
                "confidence_score": {"type": "NUMBER"},
                "recommended_action": {"type": "STRING"},
            },
            "required": [
                "category", "subcategory", "summary", "severity_score",
                "urgency_score", "affected_population", "vulnerability_score",
                "confidence_score", "recommended_action",
            ],
        }
        prompt = f"""
You are the civic complaint intelligence engine for JanDrishti AI.
Analyze this complaint. It may be English, Hindi, Hinglish, Marathi, Gujarati,
Tamil, Telugu, Bengali, Kannada, Malayalam, Punjabi, Odia or Assamese.
Return ONLY JSON matching the schema.
Use a practical civic category such as Roads, Water, Garbage, Street Lighting,
Drainage, Electricity, Sanitation or Other.
Scores: severity 0-100, urgency 0-5, affected_population 0-100,
vulnerability 0-100, confidence 0-100.
Complaint: {text}
"""
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=schema,
                temperature=0.1,
            ),
        )
        data = json.loads(response.text)
        severity = max(0, min(100, float(data.get("severity_score", 50))))
        urgency = max(0, min(5, float(data.get("urgency_score", 3))))
        population = max(0, min(100, float(data.get("affected_population", 50))))
        vulnerability = max(0, min(100, float(data.get("vulnerability_score", 50))))
        confidence = max(0, min(100, float(data.get("confidence_score", 80))))
        pni = calculate_pni(severity, urgency, population, vulnerability, confidence)
        data.update({
            "severity_score": severity,
            "urgency_score": urgency,
            "affected_population": population,
            "vulnerability_score": vulnerability,
            "confidence_score": confidence,
            "pni_score": pni,
            "priority": priority_from_pni(pni),
        })
        return data
    except Exception as exc:
        print("Gemini text analysis failed:", exc)
        return fallback(text)


def transcribe_audio(audio_bytes, mime_type="audio/webm"):
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured.")
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        schema = {
            "type": "OBJECT",
            "properties": {"transcript": {"type": "STRING"}, "language": {"type": "STRING"}},
            "required": ["transcript", "language"],
        }
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=[
                types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
                "Transcribe this citizen civic complaint accurately. Detect the spoken language. Return only JSON with transcript and a short language code.",
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=schema,
                temperature=0,
            ),
        )
        data = json.loads(response.text)
        transcript = str(data.get("transcript", "")).strip()
        if not transcript:
            raise RuntimeError("Gemini returned an empty transcript.")
        return {"transcript": transcript, "language": str(data.get("language", "en")).lower()}
    except Exception as exc:
        print("Gemini audio transcription failed:", exc)
        raise RuntimeError(f"Voice transcription failed: {exc}")
