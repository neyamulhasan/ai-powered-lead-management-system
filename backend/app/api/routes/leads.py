from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import LeadStatus, LeadTemperature
from app.schemas.lead import (
    LeadCreate,
    LeadCreateResponse,
    LeadDetailResponse,
    LeadListResponse,
    LeadStatusUpdate,
    LeadUpdate,
    ProcessingStepStatus,
)
from app.services import lead_service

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
def create_lead(payload: LeadCreate, db: Session = Depends(get_db)) -> LeadCreateResponse:
    lead = lead_service.create_lead(db, payload)
    return LeadCreateResponse(
        lead=lead_service.serialize_lead_detail(lead),
        ai_analysis=ProcessingStepStatus(status="skipped", detail="AI analysis not configured yet."),
        email_notification=ProcessingStepStatus(status="skipped", detail="Notification not configured yet."),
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


@router.delete("/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lead(lead_id: int, db: Session = Depends(get_db)) -> Response:
    lead = _get_lead_or_404(db, lead_id)
    lead_service.delete_lead(db, lead)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
