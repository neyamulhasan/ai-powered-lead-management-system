import html
import logging
from dataclasses import dataclass

import httpx

from app.core.config import Settings, get_settings
from app.models import Lead, LeadAnalysis

logger = logging.getLogger("lead_management.email")

RESEND_API_URL = "https://api.resend.com/emails"


class EmailServiceError(Exception):
    """Raised when sending a notification through Resend fails."""


@dataclass
class EmailSendResult:
    provider: str
    provider_message_id: str | None


def _build_email_subject(lead: Lead, analysis: LeadAnalysis | None) -> str:
    temp_label = f"[{analysis.temperature}] " if analysis else ""
    company_label = f" ({lead.company})" if lead.company else ""
    return f"{temp_label}New Lead: {lead.name}{company_label}"


def _build_email_bodies(lead: Lead, analysis: LeadAnalysis | None) -> tuple[str, str]:
    esc = html.escape
    phone_display = lead.phone or "Not provided"
    company_display = lead.company or "Not provided"

    if analysis:
        ai_text = (
            f"AI Temperature: {analysis.temperature}\n"
            f"AI Summary: {analysis.summary}\n"
            f"Recommended Action: {analysis.recommended_action}\n"
        )
        ai_html = (
            "<h3>AI Lead Analysis</h3>"
            f"<p><strong>Temperature:</strong> {esc(analysis.temperature)}</p>"
            f"<p><strong>Summary:</strong> {esc(analysis.summary)}</p>"
            f"<p><strong>Recommended Action:</strong> {esc(analysis.recommended_action)}</p>"
        )
    else:
        ai_text = "AI Analysis: Not available at the time of notification.\n"
        ai_html = (
            "<h3>AI Lead Analysis</h3>"
            "<p><em>AI analysis was not available when this notification was sent.</em></p>"
        )

    text_body = (
        "New Lead Received\n"
        "=================\n"
        f"Name: {lead.name}\n"
        f"Email: {lead.email}\n"
        f"Phone: {phone_display}\n"
        f"Company: {company_display}\n"
        f"Status: {lead.status}\n\n"
        f"Message:\n{lead.message}\n\n"
        f"{ai_text}"
    )

    html_body = (
        "<h2>New Lead Received</h2>"
        f"<p><strong>Name:</strong> {esc(lead.name)}</p>"
        f"<p><strong>Email:</strong> {esc(lead.email)}</p>"
        f"<p><strong>Phone:</strong> {esc(phone_display)}</p>"
        f"<p><strong>Company:</strong> {esc(company_display)}</p>"
        f"<p><strong>Status:</strong> {esc(lead.status)}</p>"
        f"<p><strong>Message:</strong><br/>{esc(lead.message).replace(chr(10), '<br/>')}</p>"
        "<hr/>"
        f"{ai_html}"
    )

    return html_body, text_body


class ResendEmailService:
    """Dedicated client for sending lead notifications through Resend."""

    def __init__(
        self,
        settings: Settings | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._http_client = http_client

    def send_lead_notification(
        self,
        *,
        lead: Lead,
        analysis: LeadAnalysis | None,
        idempotency_key: str,
    ) -> EmailSendResult:
        api_key = self.settings.RESEND_API_KEY.strip()
        recipient = self.settings.NOTIFICATION_EMAIL.strip()
        sender = self.settings.EMAIL_FROM.strip()

        if not api_key:
            raise EmailServiceError("RESEND_API_KEY is not configured.")
        if not recipient:
            raise EmailServiceError("NOTIFICATION_EMAIL is not configured.")
        if not sender:
            raise EmailServiceError("EMAIL_FROM is not configured.")

        html_body, text_body = _build_email_bodies(lead, analysis)
        payload = {
            "from": sender,
            "to": [recipient],
            "subject": _build_email_subject(lead, analysis),
            "html": html_body,
            "text": text_body,
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Idempotency-Key": idempotency_key,
        }

        try:
            if self._http_client is not None:
                response = self._http_client.post(
                    RESEND_API_URL,
                    headers=headers,
                    json=payload,
                    timeout=self.settings.RESEND_TIMEOUT_SECONDS,
                )
            else:
                with httpx.Client(timeout=self.settings.RESEND_TIMEOUT_SECONDS) as client:
                    response = client.post(RESEND_API_URL, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            logger.warning("Resend API request timed out for lead_id=%s.", lead.id)
            raise EmailServiceError("Resend notification request timed out.") from exc
        except httpx.RequestError as exc:
            logger.warning("Resend API network error: %s", type(exc).__name__)
            raise EmailServiceError("Unable to reach Resend notification service.") from exc

        if response.status_code == 429:
            logger.warning("Resend API rate limit hit (HTTP 429).")
            raise EmailServiceError("Resend rate limit exceeded. Please retry later.")

        if response.status_code >= 400:
            logger.warning("Resend API returned HTTP %s.", response.status_code)
            raise EmailServiceError(
                f"Resend notification failed with status {response.status_code}."
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise EmailServiceError("Resend returned an invalid JSON response.") from exc

        message_id = data.get("id") if isinstance(data, dict) else None
        if not isinstance(message_id, str) or not message_id.strip():
            raise EmailServiceError("Resend response did not include a message id.")

        return EmailSendResult(provider="resend", provider_message_id=message_id.strip())


def get_email_service() -> ResendEmailService:
    return ResendEmailService()
