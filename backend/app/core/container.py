"""Application services wired once at startup (and replaceable in tests)."""

from dataclasses import dataclass

from app.core.config import Settings
from app.core.rate_limit import RateLimiter
from app.services.analysis_orchestrator import AnalysisOrchestrator
from app.services.gemini_analyzer import ContextAnalyzer, GeminiAnalyzer
from app.services.threat_intelligence import ThreatIntelProvider, build_provider


@dataclass
class Container:
    settings: Settings
    orchestrator: AnalysisOrchestrator
    limiter: RateLimiter


def build_container(
    settings: Settings,
    llm: ContextAnalyzer | None = None,
    intel: ThreatIntelProvider | None = None,
    use_default_llm: bool = True,
) -> Container:
    if llm is None and use_default_llm and settings.llm_configured:
        llm = GeminiAnalyzer(settings)
    provider = intel if intel is not None else build_provider(settings)
    return Container(
        settings=settings,
        orchestrator=AnalysisOrchestrator(settings, llm, provider),
        limiter=RateLimiter(settings.rate_limit_per_minute, settings.rate_limit_enabled),
    )
