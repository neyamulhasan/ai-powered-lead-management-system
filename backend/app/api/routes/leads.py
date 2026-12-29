from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import LeadStatus, LeadTemperature
from app.schemas.lead import (
    AnalyzeLeadResponse,
    LeadCreate,
    LeadCreateResponse,
    LeadDetailResponse,
    LeadListResponse,
    LeadStatusUpdate,
    LeadUpdate,
    NotifyLeadResponse,
)
from app.services import lead_service, lead_workflow
from app.services.ai_service import GeminiAIService, get_ai_service
from app.services.email_service import ResendEmailService, get_email_service

router = APIRouter(prefix="/api/leads", tags=["Leads"])


def _get_lead_or_404(db: Session, lead_id: int):
    lead = lead_service.get_lead_by_id(db, lead_id)
    if lead is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lead with id {lead_id} was not found.",
        )
    return lead


@router.post("", response_model=LeadCreateResponse, status_code=status.HTTP_201_CREATED)
def create_lead(
    payload: LeadCreate,
    db: Session = Depends(get_db),
    ai_service: GeminiAIService = Depends(get_ai_service),
    email_service: ResendEmailService = Depends(get_email_service),
) -> LeadCreateResponse:
    return lead_workflow.create_lead_workflow(
        db,
        payload,
        ai_service=ai_service,
        email_service=email_service,
    )


@router.get("", response_model=LeadListResponse)
def list_leads(
    search: str | None = Query(default=None, description="Search by name, email, company, or message"),
    status_filter: LeadStatus | None = Query(default=None, alias="status"),
    temperature: LeadTemperature | None = Query(default=None),
    db: Session = Depends(get_db),
) -> LeadListResponse:
    leads = lead_service.list_leads(
        db,
        search=search,
        status=status_filter,
        temperature=temperature,
    )
    items = [lead_service.serialize_lead_summary(lead) for lead in leads]
    return LeadListResponse(items=items, total=len(items))


@router.get("/{lead_id}", response_model=LeadDetailResponse)
def get_lead(lead_id: int, db: Session = Depends(get_db)) -> LeadDetailResponse:
    lead = _get_lead_or_404(db, lead_id)
    return lead_service.serialize_lead_detail(lead)


@router.put("/{lead_id}", response_model=LeadDetailResponse)
def update_lead(
    lead_id: int,
    payload: LeadUpdate,
    db: Session = Depends(get_db),
) -> LeadDetailResponse:
    lead = _get_lead_or_404(db, lead_id)
    updated = lead_service.update_lead(db, lead, payload)
    return lead_service.serialize_lead_detail(updated)


@router.patch("/{lead_id}/status", response_model=LeadDetailResponse)
def update_lead_status(
    lead_id: int,
    payload: LeadStatusUpdate,
    db: Session = Depends(get_db),
) -> LeadDetailResponse:
    lead = _get_lead_or_404(db, lead_id)
    updated = lead_service.update_lead_status(db, lead, payload.status)
    return lead_service.serialize_lead_detail(updated)


@router.post("/{lead_id}/analyze", response_model=AnalyzeLeadResponse)
def analyze_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    ai_service: GeminiAIService = Depends(get_ai_service),
) -> AnalyzeLeadResponse:
    lead = _get_lead_or_404(db, lead_id)
    analysis, step_status = lead_workflow.run_ai_analysis_for_lead(db, lead, ai_service)
    if analysis is None:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=step_status.detail or "AI analysis failed.",
        )

    refreshed_lead = lead_service.get_lead_by_id(db, lead.id)
    assert refreshed_lead is not None
    return AnalyzeLeadResponse(
        lead=lead_service.serialize_lead_detail(refreshed_lead),
        analysis=analysis,
    )


@router.post("/{lead_id}/notify", response_model=NotifyLeadResponse)
def notify_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    email_service: ResendEmailService = Depends(get_email_service),
) -> NotifyLeadResponse:
    lead = _get_lead_or_404(db, lead_id)
    log, step_status, already_notified = lead_workflow.run_notification_for_lead(
        db, lead, email_service
    )
    if step_status.status == "failed":
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=step_status.detail or "Notification failed.",
        )

    refreshed_lead = lead_service.get_lead_by_id(db, lead.id)
    assert refreshed_lead is not None
    return NotifyLeadResponse(
        lead=lead_service.serialize_lead_detail(refreshed_lead),
        notification=log,
        already_notified=already_notified,
        detail=step_status.detail or "Notification accepted by provider.",
    )


@router.delete("/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lead(lead_id: int, db: Session = Depends(get_db)) -> Response:
    lead = _get_lead_or_404(db, lead_id)
    lead_service.delete_lead(db, lead)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
