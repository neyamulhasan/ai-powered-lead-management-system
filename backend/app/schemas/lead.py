from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import LeadStatus, LeadTemperature, NotificationStatus


def _strip_required(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} cannot be empty or whitespace only.")
    return cleaned


def _strip_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class LeadBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=50)
    company: str | None = Field(default=None, max_length=120)
    message: str = Field(..., min_length=1, max_length=5000)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _strip_required(value, "name")

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        return _strip_required(value, "message")

    @field_validator("phone", "company")
    @classmethod
    def validate_optional_text(cls, value: str | None) -> str | None:
        return _strip_optional(value)


class LeadCreate(LeadBase):
    status: LeadStatus = LeadStatus.NEW


class LeadUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=50)
    company: str | None = Field(default=None, max_length=120)
    message: str | None = Field(default=None, min_length=1, max_length=5000)
    status: LeadStatus | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _strip_required(value, "name")

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _strip_required(value, "message")

    @field_validator("phone", "company")
    @classmethod
    def validate_optional_text(cls, value: str | None) -> str | None:
        return _strip_optional(value)


class LeadStatusUpdate(BaseModel):
    status: LeadStatus


class LeadAnalysisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_id: int
    temperature: LeadTemperature
    summary: str
    recommended_action: str
    created_at: datetime


class NotificationLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_id: int
    provider: str
    status: NotificationStatus
    error_message: str | None
    provider_message_id: str | None
    created_at: datetime


class LeadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    phone: str | None
    company: str | None
    message: str
    status: LeadStatus
    created_at: datetime
    updated_at: datetime
    latest_analysis: LeadAnalysisRead | None = None
    latest_notification: NotificationLogRead | None = None


class LeadDetailResponse(LeadResponse):
    analyses: list[LeadAnalysisRead] = Field(default_factory=list)
    notifications: list[NotificationLogRead] = Field(default_factory=list)


class ProcessingStepStatus(BaseModel):
    status: Literal["succeeded", "accepted", "failed", "skipped"]
    detail: str | None = None


class LeadCreateResponse(BaseModel):
    lead: LeadDetailResponse
    ai_analysis: ProcessingStepStatus
    email_notification: ProcessingStepStatus


class AnalyzeLeadResponse(BaseModel):
    lead: LeadDetailResponse
    analysis: LeadAnalysisRead
    status: Literal["succeeded"] = "succeeded"


class NotifyLeadResponse(BaseModel):
    lead: LeadDetailResponse
    notification: NotificationLogRead
    status: Literal["accepted"] = "accepted"
    already_notified: bool = False
    detail: str


class LeadListResponse(BaseModel):
    items: list[LeadResponse]
    total: int


class DashboardStatsResponse(BaseModel):
    total_leads: int
    by_status: dict[str, int]
    by_temperature: dict[str, int]
