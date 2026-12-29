import logging

from sqlalchemy.orm import Session

from app.models import Lead, LeadAnalysis
from app.schemas.lead import (
    LeadCreate,
    LeadCreateResponse,
    ProcessingStepStatus,
)
from app.services import lead_service
from app.services.ai_service import AIServiceError, GeminiAIService

logger = logging.getLogger("lead_management.workflow")


def run_ai_analysis_for_lead(
    db: Session,
    lead: Lead,
    ai_service: GeminiAIService,
) -> tuple[LeadAnalysis | None, ProcessingStepStatus]:
    """Analyze a persisted lead and store the result without altering lead.status."""
    try:
        result = ai_service.analyze_lead(
            name=lead.name,
            email=lead.email,
            phone=lead.phone,
            company=lead.company,
            message=lead.message,
        )
    except AIServiceError as exc:
        logger.warning("AI analysis failed for lead_id=%s: %s", lead.id, exc)
        return None, ProcessingStepStatus(status="failed", detail=str(exc))

    analysis = LeadAnalysis(
        lead_id=lead.id,
        temperature=result.lead_temperature.value,
        summary=result.summary,
        recommended_action=result.recommended_action,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return analysis, ProcessingStepStatus(
        status="succeeded",
        detail=f"Lead categorized as {analysis.temperature}.",
    )


def create_lead_workflow(
    db: Session,
    payload: LeadCreate,
    ai_service: GeminiAIService,
) -> LeadCreateResponse:
    """
    Execute lead creation workflow reliably:
    1. Save lead to database (never rolled back by downstream failures).
    2. Attempt AI analysis and store successful result.
    3. Return lead and independent processing statuses.
    """
    lead = lead_service.create_lead(db, payload)
    _, ai_status = run_ai_analysis_for_lead(db, lead, ai_service)

    refreshed_lead = lead_service.get_lead_by_id(db, lead.id)
    assert refreshed_lead is not None

    return LeadCreateResponse(
        lead=lead_service.serialize_lead_detail(refreshed_lead),
        ai_analysis=ai_status,
        email_notification=ProcessingStepStatus(
            status="skipped", detail="Notification not configured yet."
        ),
    )
