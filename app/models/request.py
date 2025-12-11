"""API request models."""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any


class AgentRequest(BaseModel):
    """Request model for the chat endpoint."""

    prompt: str = Field(..., description="User's input prompt")
    user_id: str = Field(..., description="Unique user identifier for observability")
    session_id: str = Field(..., description="Session identifier for conversation grouping")
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional metadata for the request"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "prompt": "What's the weather like in Tokyo?",
                    "user_id": "user_123",
                    "session_id": "session_456",
                    "metadata": {"source": "web_app", "version": "1.0"}
                }
            ]
        }
    }
