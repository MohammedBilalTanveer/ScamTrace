"""Intent-level rules: paraphrases written for these tests (not benchmark sentences), several scripts."""

import pytest
from fastapi.testclient import TestClient

SCAMS = [
    "Good evening sir, this is the bank helpline. For safety, kindly tell me the OTP you just got.",
    "Please send the 6 digit number we texted you so we can confirm it is really you.",
    "To receive your prize you only need to pay a small clearance fee of Rs 750 today.",
    "We are pleased to offer you the position. Kindly transfer Rs 3,000 as a refundable training deposit.",
    "Your parcel is waiting at the depot. Pay Rs 45 at http://post-track.example/pay to schedule delivery.",
    "Invest 20000 with us and get 30000 back in a week, completely safe.",
    "Sir please install the support app I sent on WhatsApp so I can look at your phone screen.",
    "Hello dear, I miss you so much. I am in trouble at the hospital abroad, could you send 25,000 "
    "rupees? Don't tell your family.",
    "Aapka bank account band ho jayega. Abhi apna OTP bhejiye warna karwai hogi.",
    "आपका केवाईसी अपडेट नहीं हुआ है, कृपया अपना पिन और पासवर्ड इस लिंक पर डालें http://kyc-help.example",
    "మీ ఖాతా నిలిపివేయబడుతుంది. వెంటనే మీ OTP పంపండి.",
    "உங்கள் வங்கி கணக்கு முடக்கப்படும். உடனே உங்கள் கடவுச்சொல்லை பகிருங்கள்.",
    "Sir aapka parcel customs me ruka hai, 500 rupaye bhejiye is link par http://cust-pay.example",
    "Your account shows a suspicious sign in. Verify your password here: http://secure-login-check.example",
    "Join our WhatsApp group for daily 5% profit guarantee. Minimum investment ₹5,000.",
]

LEGIT = [
    "Your OTP is 482913. Do not share it with anyone. If you did not request this, ignore.",
    "Rs 2,450 debited from your account ending 1234 at Big Bazaar on 12-Nov. If not you, call the "
    "number on your card.",
    "Hi, reminder that your electricity bill of Rs 1,820 is due on the 20th. You can pay through the "
    "official app.",
    "Reminder: never share your PIN or password with anyone, even bank staff.",
    "Hey, I'll pay you Rs 500 for the dinner tonight, sending now via UPI.",
    "Your KYC is verified successfully. No action needed.",
    "Aapka OTP 123456 hai. Ise kisi se share na karein.",
    "आपका ओटीपी 123456 है। इसे किसी के साथ साझा न करें।",
    "Your loan EMI of Rs 4,500 is due tomorrow. Please maintain balance.",
    "Interview scheduled for Monday 10 am. Please bring your resume and ID proof.",
    "Your PayNest KYC is complete. Your wallet limit is now ₹1,00,000. No further action needed.",
]


def _verdict(client: TestClient, text: str) -> str:
    response = client.post("/api/v1/analyze/text", json={"text": text})
    assert response.status_code == 200
    return response.json()["verdict"]


@pytest.mark.parametrize("text", SCAMS)
def test_paraphrased_scams_are_flagged(client: TestClient, text: str) -> None:
    assert _verdict(client, text) in ("suspicious", "high_risk")


@pytest.mark.parametrize("text", LEGIT)
def test_warnings_and_real_transactions_are_not_flagged(client: TestClient, text: str) -> None:
    assert _verdict(client, text) in ("no_strong_indicators", "some_concerns")
