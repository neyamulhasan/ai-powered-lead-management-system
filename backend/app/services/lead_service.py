from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Lead, LeadStatus, LeadTemperature
from app.schemas.lead import (
    DashboardStatsResponse,
    LeadCreate,
    LeadDetailResponse,
    LeadResponse,
    LeadUpdate,
)


def serialize_lead_summary(lead: Lead) -> LeadResponse:
    latest_analysis = lead.analyses[0] if lead.analyses else None
    latest_notification = lead.notifications[0] if lead.notifications else None
    return LeadResponse(
        id=lead.id,
        name=lead.name,
        email=lead.email,
        phone=lead.phone,
        company=lead.company,
        message=lead.message,
        status=LeadStatus(lead.status),
        created_at=lead.created_at,
        updated_at=lead.updated_at,
        latest_analysis=latest_analysis,
        latest_notification=latest_notification,
    )


def serialize_lead_detail(lead: Lead) -> LeadDetailResponse:
    summary = serialize_lead_summary(lead)
    return LeadDetailResponse(
        **summary.model_dump(),
        analyses=lead.analyses,
        notifications=lead.notifications,
    )


def create_lead(db: Session, payload: LeadCreate) -> Lead:
    lead = Lead(
        name=payload.name,
        email=str(payload.email),
        phone=payload.phone,
        company=payload.company,
        message=payload.message,
        status=payload.status.value,
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return get_lead_by_id(db, lead.id)  # type: ignore[return-value]


def get_lead_by_id(db: Session, lead_id: int) -> Lead | None:
    stmt = (
        select(Lead)
        .options(selectinload(Lead.analyses), selectinload(Lead.notifications))
        .where(Lead.id == lead_id)
    )
    return db.scalar(stmt)


def list_leads(
    db: Session,
    search: str | None = None,
    status: LeadStatus | None = None,
    temperature: LeadTemperature | None = None,
) -> list[Lead]:
    stmt = (
        select(Lead)
        .options(selectinload(Lead.analyses), selectinload(Lead.notifications))
        .order_by(Lead.created_at.desc(), Lead.id.desc())
    )

    if status is not None:
        stmt = stmt.where(Lead.status == status.value)

    if search:
        cleaned = search.strip()
        if cleaned:
            escaped = (
                cleaned.replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            term = f"%{escaped}%"
            stmt = stmt.where(
                or_(
                    Lead.name.ilike(term, escape="\\"),
                    Lead.email.ilike(term, escape="\\"),
                    Lead.company.ilike(term, escape="\\"),
                    Lead.message.ilike(term, escape="\\"),
                )
            )

    leads = list(db.scalars(stmt).all())

    if temperature is not None:
        leads = [
            lead
            for lead in leads
            if lead.analyses and lead.analyses[0].temperature == temperature.value
        ]

    return leads


def update_lead(db: Session, lead: Lead, payload: LeadUpdate) -> Lead:
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if field == "status" and value is not None:
            setattr(lead, field, value.value)
        elif field == "email" and value is not None:
            setattr(lead, field, str(value))
        else:
            setattr(lead, field, value)

    db.add(lead)
    db.commit()
    return get_lead_by_id(db, lead.id)  # type: ignore[return-value]


def update_lead_status(db: Session, lead: Lead, status: LeadStatus) -> Lead:
    lead.status = status.value
    db.add(lead)
    db.commit()
    return get_lead_by_id(db, lead.id)  # type: ignore[return-value]


def delete_lead(db: Session, lead: Lead) -> None:
    db.delete(lead)
    db.commit()


def get_dashboard_stats(db: Session) -> DashboardStatsResponse:
    total_leads = db.scalar(select(func.count(Lead.id))) or 0

    by_status = {status.value: 0 for status in LeadStatus}
    status_rows = db.execute(
        select(Lead.status, func.count(Lead.id)).group_by(Lead.status)
    ).all()
    for status_value, count in status_rows:
        by_status[status_value] = count

    by_temperature = {temp.value: 0 for temp in LeadTemperature}
    by_temperature["Unanalyzed"] = 0

    leads = db.scalars(select(Lead).options(selectinload(Lead.analyses))).all()
    for lead in leads:
        if lead.analyses:
            temp = lead.analyses[0].temperature
            by_temperature[temp] = by_temperature.get(temp, 0) + 1
        else:
            by_temperature["Unanalyzed"] += 1

    return DashboardStatsResponse(
        total_leads=total_leads,
        by_status=by_status,
        by_temperature=by_temperature,
    )
