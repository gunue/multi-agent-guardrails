"""API response models."""

from pydantic import BaseModel
from typing import Any, Dict, Optional


class UsageMetrics(BaseModel):
    """Token usage metrics for the request."""

    requests: int
    input_tokens: int
    output_tokens: int
    total_tokens: int


class AgentResponse(BaseModel):
    """Response model for the chat endpoint."""

    result: str
    trace_id: Optional[str]
    session_id: str
    user_id: str
    agent_name: str
    usage: UsageMetrics
    handoffs: list[str] = []
    tools_used: list[str] = []
    metadata: Dict[str, Any] = {}
