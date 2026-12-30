import hashlib
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Lead, LeadAnalysis, NotificationLog, NotificationStatus
from app.schemas.lead import (
    LeadCreate,
    LeadCreateResponse,
    ProcessingStepStatus,
)
from app.services import lead_service
from app.services.ai_service import AIServiceError, GeminiAIService
from app.services.email_service import EmailServiceError, ResendEmailService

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


def run_notification_for_lead(
    db: Session,
    lead: Lead,
    email_service: ResendEmailService,
    analysis: LeadAnalysis | None = None,
) -> tuple[NotificationLog, ProcessingStepStatus, bool]:
    """
    Send a lead notification via Resend while preventing duplicate sends
    if an accepted notification log already exists for the lead.
    """
    existing_accepted = db.scalar(
        select(NotificationLog)
        .where(
            NotificationLog.lead_id == lead.id,
            NotificationLog.status == NotificationStatus.ACCEPTED.value,
        )
        .order_by(NotificationLog.created_at.desc(), NotificationLog.id.desc())
    )
    if existing_accepted is not None:
        return (
            existing_accepted,
            ProcessingStepStatus(
                status="accepted",
                detail="Notification already accepted by provider; duplicate send prevented.",
            ),
            True,
        )

    attempt_count = len(lead.notifications) + 1
    lead_fingerprint = hashlib.sha256(
        f"{lead.id}:{lead.email}:{lead.created_at.isoformat()}".encode("utf-8")
    ).hexdigest()[:12]
    idempotency_key = f"lead-{lead.id}-{lead_fingerprint}-attempt-{attempt_count}"
    latest_analysis = analysis or (lead.analyses[0] if lead.analyses else None)

    try:
        send_result = email_service.send_lead_notification(
            lead=lead,
            analysis=latest_analysis,
            idempotency_key=idempotency_key,
        )
    except EmailServiceError as exc:
        logger.warning("Email notification failed for lead_id=%s: %s", lead.id, exc)
        failed_log = NotificationLog(
            lead_id=lead.id,
            provider="resend",
            status=NotificationStatus.FAILED.value,
            error_message=str(exc),
            provider_message_id=None,
        )
        db.add(failed_log)
        db.commit()
        db.refresh(failed_log)
        return (
            failed_log,
            ProcessingStepStatus(status="failed", detail=str(exc)),
            False,
        )

    accepted_log = NotificationLog(
        lead_id=lead.id,
        provider=send_result.provider,
        status=NotificationStatus.ACCEPTED.value,
        error_message=None,
        provider_message_id=send_result.provider_message_id,
    )
    db.add(accepted_log)
    db.commit()
    db.refresh(accepted_log)
    return (
        accepted_log,
        ProcessingStepStatus(
            status="accepted",
            detail="Provider accepted notification request (delivery is asynchronous).",
        ),
        False,
    )


def create_lead_workflow(
    db: Session,
    payload: LeadCreate,
    ai_service: GeminiAIService,
    email_service: ResendEmailService,
) -> LeadCreateResponse:
    """
    Execute lead creation workflow reliably:
    1. Save lead to database (never rolled back by downstream failures).
    2. Attempt AI analysis and store successful result.
    3. Attempt email notification and log result.
    4. Return lead and independent processing statuses.
    """
    lead = lead_service.create_lead(db, payload)
    analysis, ai_status = run_ai_analysis_for_lead(db, lead, ai_service)
    _, email_status, _ = run_notification_for_lead(
        db, lead, email_service, analysis=analysis
    )

    refreshed_lead = lead_service.get_lead_by_id(db, lead.id)
    assert refreshed_lead is not None

    return LeadCreateResponse(
        lead=lead_service.serialize_lead_detail(refreshed_lead),
        ai_analysis=ai_status,
        email_notification=email_status,
    )
