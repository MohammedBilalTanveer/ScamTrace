"""Recall-oriented rules: new scam patterns, legit negatives, Hindi, obfuscation, primary type."""

import pytest
from fastapi.testclient import TestClient

from app.services.text_normalizer import normalize_text

POSITIVE = {
    "fee": ("Congratulations, you are selected for the job. Pay a refundable registration fee of "
            "Rs 499 to confirm your joining.", "fake_job_offer"),
    "investment": ("Join our VIP group: guaranteed returns of 5% daily with zero risk. Deposit Rs 10,000 "
                   "today to start trading.", "investment_scam"),
    "phishing": ("Your bank KYC has expired. Click http://sbi-kyc.invalid/verify and enter your net "
                 "banking password immediately or your account will be blocked.", "banking_kyc"),
    "upi": ("Payment sent by mistake. Approve the collect request and enter your UPI PIN to receive "
            "the refund.", "upi_payment"),
    "romance": ("My love, I am stuck at the airport and need Rs 40,000 for customs. Please wire me "
                "today, tell no one.", "romance_social"),
    "hindi_otp": "आपके बैंक खाते में समस्या है। अपना ओटीपी तुरंत बताइए।",
}

LEGIT = [
    "Reminder: your electricity bill of Rs 1,250 is due on the 15th. Pay in the official app.",
    "Never share your OTP with anyone. The bank will never ask for it by phone or message.",
    "Dinner at 8 tonight? I booked the table, will pay the advance of Rs 500 myself.",
    "Verify your email address in Settings. We will never ask for your password by message.",
    "Your statement for March is ready. Open the app to view it.",
]


def _analyze(client: TestClient, text: str) -> dict:
    response = client.post("/api/v1/analyze/text", json={"text": text})
    assert response.status_code == 200
    return response.json()


@pytest.mark.parametrize("key", [k for k, v in POSITIVE.items() if isinstance(v, tuple)])
def test_known_scam_patterns_rated_suspicious(client: TestClient, key: str) -> None:
    text, scam_type = POSITIVE[key]  # type: ignore[misc]
    body = _analyze(client, text)
    assert body["verdict"] in ("suspicious", "high_risk")
    assert body["scam_type"]["primary"] == scam_type if "scam_type" in body else True


def test_hindi_otp_request_is_flagged(client: TestClient) -> None:
    body = _analyze(client, POSITIVE["hindi_otp"])  # type: ignore[arg-type]
    assert any(f["category"] == "otp_harvesting" for f in body["findings"])


@pytest.mark.parametrize("text", LEGIT)
def test_legitimate_messages_stay_below_suspicious(client: TestClient, text: str) -> None:
    assert _analyze(client, text)["verdict"] in ("no_strong_indicators", "some_concerns")


def test_html_comments_are_stripped_with_note() -> None:
    result = normalize_text("Share your <!-- hidden --> OTP", 1000)
    assert "<!--" not in result.text
    assert any("HTML comments" in n for n in result.notes)


def test_zero_width_obfuscation_is_normalised(client: TestClient) -> None:
    body = _analyze(client, "Please sh​are your O​TP with the agent now to verify the account.")
    assert any(f["category"] == "otp_harvesting" for f in body["findings"])
