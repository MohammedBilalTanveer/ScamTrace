import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.schemas.common import Category, Confidence, ScamType, Severity
from app.services.gemini_analyzer import LlmFinding, LlmOutput, OcrOutput, ProviderError
from app.services.threat_intelligence import IntelResult, NoneProvider


class FakeLLM:
    """Stand-in for Gemini. Never touches the network."""

    def __init__(self, output: LlmOutput | None = None, error: ProviderError | None = None,
                 ocr: OcrOutput | None = None) -> None:
        self.output = output or LlmOutput(findings=[], scam_type=ScamType.NONE_DETECTED)
        self.error = error
        self.ocr_output = ocr
        self.analyze_calls: list[str] = []
        self.languages: list[str] = []
        self.ocr_calls = 0

    async def analyze(self, text: str, rule_categories: list[str],
                      response_language: str = "en") -> LlmOutput:
        self.analyze_calls.append(text)
        self.languages.append(response_language)
        if self.error:
            raise self.error
        return self.output

    async def ocr(self, image_bytes: bytes, mime_type: str) -> OcrOutput:
        self.ocr_calls += 1
        if self.error:
            raise self.error
        assert self.ocr_output is not None
        return self.ocr_output


class FakeIntel:
    name = "google_safe_browsing"
    enabled = True

    def __init__(self, result: IntelResult) -> None:
        self.result = result
        self.calls: list[str] = []

    async def check(self, url: str) -> IntelResult:
        self.calls.append(url)
        return self.result


def make_settings(**overrides) -> Settings:
    base = {"rate_limit_enabled": False, "frontend_origins": "http://localhost:5173",
            "app_env": "test"}
    base.update(overrides)
    return Settings(_env_file=None, **base)


def make_client(llm=None, intel=None, **settings) -> TestClient:
    app = create_app(make_settings(**settings), llm=llm, intel=intel or NoneProvider())
    return TestClient(app)


@pytest.fixture
def client() -> TestClient:
    return make_client()


def llm_finding(category=Category.URGENCY_PRESSURE, quote="act now", severity=Severity.MEDIUM,
                confidence=Confidence.HIGH, explanation="This rushes the reader to act.") -> LlmFinding:
    return LlmFinding(category=category, severity=severity, confidence=confidence, quote=quote,
                      explanation=explanation)


JOB_SCAM = ("Hi! You are selected for a work-from-home data entry job. Earn 4000 per day, no "
            "interview needed. Only 5 seats left. Pay a refundable registration fee of ₹499 today "
            "to confirm your seat.")
KYC_SCAM = ("Dear customer, your SBI account will be blocked today. Update KYC at "
            "https://sbi-kyc-update.xyz/login and share the OTP you receive.")
LEGIT_OTP = "Your OTP is 482913. Do not share it with anyone. Banks never ask for your OTP."
