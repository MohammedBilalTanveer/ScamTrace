from fastapi import Request

from app.core.container import Container
from app.services.analysis_orchestrator import AnalysisOrchestrator


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_orchestrator(request: Request) -> AnalysisOrchestrator:
    return request.app.state.container.orchestrator
