"""Government ticket adapter.

This is a local/mock adapter so the complete action-layer workflow can be
 demonstrated without credentials for a real municipal system. Replace the
 create/update methods with the target government's API client when available.
"""
from datetime import datetime


def create_ticket(complaint, recommendation):
    return {
        "ticket_id": f"GOV-{complaint.tracking_id}",
        "department": recommendation.get("responsible_department", "Municipal Operations"),
        "project": recommendation.get("project_recommendation", "Civic intervention"),
        "status": "OPEN",
        "created_at": datetime.utcnow().isoformat(),
        "integration": "local_mock_government_api",
    }


def status_for_complaint(status):
    return {
        "new": "OPEN",
        "reviewed": "UNDER_REVIEW",
        "dispatched": "FIELD_ACTION",
        "resolved": "RESOLVED",
    }.get(status, "OPEN")
