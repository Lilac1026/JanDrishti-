"""Explainable civic project/action recommendations."""

RULES = {
    "Roads": {
        "project": "Targeted road and pothole repair",
        "department": "Public Works / Roads",
        "action": "Inspect the road segment, mark severe potholes and schedule patching or resurfacing.",
        "scheme": "Urban Road Maintenance Program",
    },
    "Water": {
        "project": "Pipeline leakage repair and water-service restoration",
        "department": "Water Supply Department",
        "action": "Inspect the pipeline, isolate the leak and restore reliable water service.",
        "scheme": "Urban Water Supply Improvement",
    },
    "Garbage": {
        "project": "Focused waste collection and hotspot cleanup",
        "department": "Municipal Sanitation",
        "action": "Dispatch a sanitation team, remove accumulated waste and increase collection frequency.",
        "scheme": "Solid Waste Management Action",
    },
    "Street Lighting": {
        "project": "Streetlight restoration",
        "department": "Electrical / Municipal Works",
        "action": "Inspect the affected lights, replace failed components and verify night-time illumination.",
        "scheme": "Safe Streets Lighting Program",
    },
    "Drainage": {
        "project": "Drainage desilting and waterlogging mitigation",
        "department": "Drainage / Public Works",
        "action": "Clear blocked drains, inspect the outfall and restore drainage capacity before the next rainfall.",
        "scheme": "Urban Drainage Resilience",
    },
    "Electricity": {
        "project": "Electrical safety and supply restoration",
        "department": "Electrical Utility",
        "action": "Inspect the reported line/transformer, isolate hazards and restore safe supply.",
        "scheme": "Local Power Reliability Program",
    },
    "Sanitation": {
        "project": "Sanitation facility and sewage response",
        "department": "Municipal Sanitation",
        "action": "Inspect the sanitation/sewerage issue and dispatch the appropriate maintenance team.",
        "scheme": "Urban Sanitation Improvement",
    },
}


def recommend(category, context, pni):
    rule = RULES.get(category, {
        "project": "Targeted civic service intervention",
        "department": "Municipal Operations",
        "action": "Inspect the reported location and initiate the relevant civic response.",
        "scheme": "General Civic Improvement",
    })
    if float(context.get("deprivation_score", 50)) >= 70:
        action = rule["action"] + " Prioritize the location because of elevated deprivation/vulnerability context."
    elif float(context.get("infrastructure_deficit_score", 50)) >= 70:
        action = rule["action"] + " Prioritize the asset deficit identified for this ward."
    else:
        action = rule["action"]
    return {
        "project_recommendation": rule["project"],
        "responsible_department": rule["department"],
        "recommended_action": action,
        "active_scheme": rule["scheme"],
        "reason": f"PNI {pni} with ward deprivation {context.get('deprivation_score', 50)} and infrastructure deficit {context.get('infrastructure_deficit_score', 50)}.",
    }
