from sqlalchemy.orm import Session

from ..models import Complaint, DecisionInsight
from .context import get_context, nearby_count, volume_score, enhanced_pni, priority_from_pni
from .recommendations import recommend


def enrich_complaint(dbx: Session, complaint: Complaint, ai: dict, source_image_path=None):
    """Fuse AI output with local ward context and spatial complaint volume."""
    context = get_context(
        complaint.district,
        complaint.ward_block,
        complaint.category,
    )
    count = nearby_count(dbx, complaint)
    cluster_volume = volume_score(count)
    enhanced = enhanced_pni(ai, context, cluster_volume)
    rec = recommend(complaint.category, context, enhanced)

    complaint.pni_score = enhanced
    complaint.priority = priority_from_pni(enhanced)
    complaint.active_scheme = rec["active_scheme"]

    insight = (
        dbx.query(DecisionInsight)
        .filter(DecisionInsight.complaint_id == complaint.id)
        .first()
    )
    if not insight:
        insight = DecisionInsight(complaint_id=complaint.id)
        dbx.add(insight)

    insight.base_pni = float(ai.get("pni_score", 0))
    insight.cluster_volume_score = cluster_volume
    insight.deprivation_score = float(context.get("deprivation_score", 50))
    insight.population_density_score = float(context.get("population_density_score", 50))
    insight.infrastructure_deficit_score = float(context.get("infrastructure_deficit_score", 50))
    insight.context_vulnerability_score = float(context.get("vulnerability_score", 50))
    insight.enhanced_pni = enhanced
    insight.project_recommendation = rec["project_recommendation"]
    insight.responsible_department = rec["responsible_department"]
    insight.recommended_action = rec["recommended_action"]
    insight.active_scheme = rec["active_scheme"]
    insight.reasoning = rec["reason"]
    insight.context_source = context.get("source", "synthetic_demo_default")
    if source_image_path:
        insight.source_image_path = source_image_path

    return insight


def backfill(dbx: Session):
    """Populate DecisionInsight for old complaints created before this module."""
    complaints = dbx.query(Complaint).all()
    for complaint in complaints:
        if dbx.query(DecisionInsight).filter(DecisionInsight.complaint_id == complaint.id).first():
            continue
        ai = {
            "category": complaint.category,
            "severity_score": complaint.severity_score,
            "urgency_score": complaint.urgency_score,
            "affected_population": complaint.affected_population,
            "vulnerability_score": complaint.vulnerability_score,
            "confidence_score": complaint.confidence_score,
            "pni_score": complaint.pni_score,
        }
        enrich_complaint(dbx, complaint, ai)
    dbx.commit()
