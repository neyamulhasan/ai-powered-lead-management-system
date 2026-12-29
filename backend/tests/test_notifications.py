import json

import httpx

from app.core.config import Settings
from app.main import app
from app.services.ai_service import GeminiAIService, get_ai_service
from app.services.email_service import ResendEmailService, get_email_service


def _resend_settings() -> Settings:
    return Settings(
        GEMINI_API_KEY="test-gemini-key",
        RESEND_API_KEY="re_test_key",
        NOTIFICATION_EMAIL="sales@company.com",
        EMAIL_FROM="Leads <onboarding@resend.dev>",
    )


def _sample_payload(**overrides):
    data = {
        "name": "Alex Rivera",
        "email": "alex@startup.io",
        "phone": "+1-555-0177",
        "company": "Startup IO",
        "message": "Need a quote for 50 team seats.",
    }
    data.update(overrides)
    return data


def test_resend_success_and_duplicate_prevention(client):
    ai_client = httpx.Client(
        transport=httpx.MockTransport(
            lambda _req: httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {
                                        "text": json.dumps(
                                            {
                                                "lead_temperature": "Hot",
                                                "summary": "Seeking quote for 50 seats.",
                                                "recommended_action": "Send quote today.",
                                            }
                                        )
                                    }
                                ]
                            }
                        }
                    ]
                },
            )
        )
    )

    resend_calls = []

    def resend_handler(request: httpx.Request) -> httpx.Response:
        resend_calls.append(request)
        assert request.headers["Authorization"] == "Bearer re_test_key"
        assert "Idempotency-Key" in request.headers
        payload = json.loads(request.content.decode("utf-8"))
        assert payload["to"] == ["sales@company.com"]
        assert "Hot" in payload["subject"]
        assert "Seeking quote for 50 seats." in payload["html"]
        return httpx.Response(200, json={"id": "email_abc123"})

    resend_client = httpx.Client(transport=httpx.MockTransport(resend_handler))

    settings = _resend_settings()
    app.dependency_overrides[get_ai_service] = lambda: GeminiAIService(
        settings=settings, http_client=ai_client
    )
    app.dependency_overrides[get_email_service] = lambda: ResendEmailService(
        settings=settings, http_client=resend_client
    )

    res = client.post("/api/leads", json=_sample_payload())
    assert res.status_code == 201
    body = res.json()
    lead_id = body["lead"]["id"]
    assert body["email_notification"]["status"] == "accepted"
    assert body["lead"]["latest_notification"]["status"] == "accepted"
    assert body["lead"]["latest_notification"]["provider_message_id"] == "email_abc123"
    assert len(resend_calls) == 1

    # Repeated notify request must not send a duplicate email
    dup_res = client.post(f"/api/leads/{lead_id}/notify")
    assert dup_res.status_code == 200
    assert dup_res.json()["already_notified"] is True
    assert len(resend_calls) == 1


def test_resend_failure_does_not_rollback_lead_and_allows_retry(client):
    attempt = 0

    def resend_handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempt
        attempt += 1
        if attempt == 1:
            return httpx.Response(500, json={"message": "Internal Resend error"})
        return httpx.Response(200, json={"id": "email_retry_456"})

    settings = _resend_settings()
    app.dependency_overrides[get_email_service] = lambda: ResendEmailService(
        settings=settings,
        http_client=httpx.Client(transport=httpx.MockTransport(resend_handler)),
    )

    res = client.post("/api/leads", json=_sample_payload())
    assert res.status_code == 201
    body = res.json()
    lead_id = body["lead"]["id"]
    assert body["email_notification"]["status"] == "failed"
    assert body["lead"]["latest_notification"]["status"] == "failed"

    # Lead exists in DB
    assert client.get(f"/api/leads/{lead_id}").status_code == 200

    # Retry succeeds and records accepted log
    retry_res = client.post(f"/api/leads/{lead_id}/notify")
    assert retry_res.status_code == 200
    assert retry_res.json()["already_notified"] is False
    assert retry_res.json()["notification"]["status"] == "accepted"
    assert retry_res.json()["notification"]["provider_message_id"] == "email_retry_456"
    assert len(retry_res.json()["lead"]["notifications"]) == 2
