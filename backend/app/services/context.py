"""Ward-level civic context and lightweight spatial intelligence.

The context files bundled with the demo are SYNTHETIC demo data. Replace them
with verified municipal/Census/infrastructure datasets before a real deployment.
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT / "data"


def _load(name):
    path = DATA_DIR / name
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


WARD_CONTEXT = _load("ward_context.json")
INFRASTRUCTURE = _load("infrastructure.json")

DEFAULT_CONTEXT = {
    "deprivation_score": 50.0,
    "population_density_score": 50.0,
    "vulnerability_score": 50.0,
    "infrastructure_deficit_score": 50.0,
    "population_estimate": 50000,
    "source": "synthetic_demo_default",
}


def _key(district, ward):
    return f"{(district or '').strip().lower()}|{(ward or '').strip().lower()}"


def get_context(district, ward, category=None):
    """Return merged ward + infrastructure context with safe defaults."""
    key = _key(district, ward)
    ctx = dict(DEFAULT_CONTEXT)
    ctx.update(WARD_CONTEXT.get(key, {}))

    infra = INFRASTRUCTURE.get(key, {})
    if category:
        cat = infra.get("categories", {}).get(category)
        if isinstance(cat, dict):
            ctx["infrastructure_deficit_score"] = float(
                cat.get("deficit_score", ctx["infrastructure_deficit_score"])
            )
            ctx["asset_count"] = cat.get("asset_count", 0)
            ctx["service_coverage_score"] = cat.get("service_coverage_score", 50)
            ctx["infrastructure_note"] = cat.get("note", "")

    ctx["district"] = district
    ctx["ward_block"] = ward
    return ctx


def nearby_count(dbx, complaint, radius_km=2.0):
    """Small SQLite-friendly spatial count; no PostGIS extension required."""
    model = complaint.__class__
    lat1 = float(complaint.lat)
    lon1 = float(complaint.lon)
    lat_delta = radius_km / 111.0
    lon_delta = radius_km / max(1.0, 111.0 * abs(math.cos(math.radians(lat1))))
    rows = dbx.query(model).filter(
        model.id != complaint.id,
        model.lat.between(lat1 - lat_delta, lat1 + lat_delta),
        model.lon.between(lon1 - lon_delta, lon1 + lon_delta),
    ).all()
    count = 0
    for row in rows:
        if row.lat is None or row.lon is None:
            continue
        lat_km = (float(row.lat) - lat1) * 111.0
        lon_km = (float(row.lon) - lon1) * 111.0 * math.cos(math.radians(lat1))
        if math.sqrt(lat_km * lat_km + lon_km * lon_km) <= radius_km:
            count += 1
    return count


def volume_score(count):
    # Saturates gracefully so one large cluster doesn't dominate everything.
    return round(min(100.0, 25.0 + 15.0 * math.sqrt(max(0, count))))


def enhanced_pni(ai, context, cluster_volume):
    """Public Need Index aligned with volume + urgency + deprivation + deficit.

    50% AI need, 20% urgency, 15% local volume, 10% deprivation, 5% infrastructure deficit.
    AI need itself contains severity, affected population, vulnerability and confidence.
    """
    severity = float(ai.get("severity_score", 50))
    urgency = float(ai.get("urgency_score", 3)) * 20.0
    population = float(ai.get("affected_population", 50))
    vulnerability = float(ai.get("vulnerability_score", 50))
    confidence = float(ai.get("confidence_score", 80))
    ai_need = (
        0.30 * severity
        + 0.20 * urgency
        + 0.20 * population
        + 0.20 * vulnerability
        + 0.10 * confidence
    )
    pni = (
        0.50 * ai_need
        + 0.20 * urgency
        + 0.15 * cluster_volume
        + 0.10 * float(context.get("deprivation_score", 50))
        + 0.05 * float(context.get("infrastructure_deficit_score", 50))
    )
    return round(max(0.0, min(100.0, pni)), 1)


def priority_from_pni(pni):
    if pni >= 75:
        return "CRITICAL"
    if pni >= 50:
        return "HIGH"
    return "MEDIUM"
