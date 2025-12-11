"""FastAPI application with multi-agent system and comprehensive observability."""

import os
from typing import Optional
import uuid
from contextlib import asynccontextmanager

# IMPORTANT: Set Langfuse environment variables BEFORE importing langfuse
# The @observe decorator initializes its client at import time
from app.config import get_settings
import base64
settings = get_settings()

os.environ["LANGFUSE_PUBLIC_KEY"] = settings.langfuse_public_key
os.environ["LANGFUSE_SECRET_KEY"] = settings.langfuse_secret_key
os.environ["LANGFUSE_HOST"] = settings.langfuse_url
os.environ["OPENAI_API_KEY"] = settings.openai_api_key

# Configure OpenTelemetry for OpenInference instrumentation (like in Langfuse docs)
LANGFUSE_AUTH = base64.b64encode(
    f"{settings.langfuse_public_key}:{settings.langfuse_secret_key}".encode()
).decode()
os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = f"{settings.langfuse_url}/api/public/otel"
os.environ["OTEL_EXPORTER_OTLP_HEADERS"] = f"Authorization=Basic {LANGFUSE_AUTH}"

# Now import langfuse after environment is configured (v3 API)
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langfuse import observe, propagate_attributes, get_client
from agents import Runner, trace as agent_trace

from app.observability import init_langfuse, init_openinference
from app.models.request import AgentRequest
from app.models.response import AgentResponse, UsageMetrics
from app.agents.triage import triage_agent
from app.tools.file_operations import FileContext
from app.security.hiddenlayer_client import hiddenlayer_client, HiddenLayerResult

langfuse_client = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize observability on application startup and cleanup on shutdown."""
    global langfuse_client

    print("🚀 Starting Multi-Agent Observability System...")

    # Environment variables already set at module import time
    # Initialize observability
    langfuse_client = init_langfuse(settings)

    # Only initialize OTLP if enabled and supported
    if settings.langfuse_otlp_enabled:
        init_openinference(settings)
    else:
        print("⚠ OpenInference/OTLP disabled (not supported by your Langfuse instance)")

    # Initialize HiddenLayer
    hiddenlayer_client.initialize(settings)
    if settings.hiddenlayer_enabled:
        print(f"✓ HiddenLayer initialized: {settings.hiddenlayer_environment}")

    print(f"✓ Langfuse initialized: {settings.langfuse_url}")
    print(f"✓ OpenInference instrumentation active")
    print(f"✓ Model: {settings.openai_model}")

    yield

    # Cleanup on shutdown
    if langfuse_client:
        langfuse_client.flush()
        print("✓ Langfuse explicit client flushed")

    # Flush the decorator's client (used by @observe) - v3 API
    try:
        langfuse = get_client()
        langfuse.flush()
        print("✓ Langfuse decorator client flushed")
    except Exception as e:
        print(f"⚠ Warning: Could not flush decorator client: {e}")


app = FastAPI(
    title=settings.app_name,
    description="Multi-agent system with comprehensive Langfuse observability",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "service": settings.app_name,
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "endpoints": {
            "chat": "/chat"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "langfuse": settings.langfuse_url,
        "model": settings.openai_model
    }


@app.post("/chat", response_model=AgentResponse)
@observe(name="multi_agent_chat")
async def chat(request: AgentRequest):
    """
    Main chat endpoint that routes requests through the multi-agent system.

    This endpoint demonstrates:
    - Langfuse @observe decorator for endpoint tracing
    - OpenAI Agents SDK trace() context for agent execution
    - User ID and session ID propagation via propagate_attributes (Langfuse v3)
    - Comprehensive usage tracking
    - Agent handoff tracking
    - Tool usage tracking

    Args:
        request: AgentRequest containing prompt, user_id, session_id, and metadata

    Returns:
        AgentResponse with result, trace information, and usage metrics

    Raises:
        HTTPException: If agent execution fails
    """
    # Generate trace ID for this conversation turn
    trace_id = uuid.uuid4().hex[:16]

    # Storage for HiddenLayer analysis results
    input_analysis: Optional[HiddenLayerResult] = None
    output_analysis: Optional[HiddenLayerResult] = None

    try:
        # ========================================
        # PHASE 1: INPUT ANALYSIS (BEFORE AGENTS)
        # ========================================

        # Analyze input with HiddenLayer
        input_analysis = await hiddenlayer_client.analyze_input(
            prompt=request.prompt,
            user_id=request.user_id,
            model=settings.openai_model,
            metadata={"session_id": request.session_id, "trace_id": trace_id, "phase": "input"}
        )

        # Block if input contains threats
        if input_analysis and input_analysis.should_block:
            langfuse = get_client()
            langfuse.update_current_trace(
                metadata=hiddenlayer_client.create_langfuse_metadata(input_analysis),
                tags=["hiddenlayer", "blocked", "input", input_analysis.blocked_by]
            )
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Request blocked by security policy",
                    "reason": f"Detected threat: {input_analysis.blocked_by}",
                    "threat_level": input_analysis.threat_level,
                    "event_id": input_analysis.event_id,
                    "detections": [
                        {
                            "detector": d.detector_name,
                            "action": d.action_taken
                        }
                        for d in input_analysis.detections
                        if d.action_taken == "block"
                    ]
                }
            )

        # ========================================
        # PHASE 2: AGENT EXECUTION
        # ========================================

        # Propagate user and session attributes to all spans (Langfuse v3)
        with propagate_attributes(
            user_id=request.user_id,
            session_id=request.session_id,
            metadata=request.metadata or {},
            tags=["multi-agent", "triage"]
        ):
            # Use SDK's trace context manager with session grouping
            with agent_trace("Agent Execution", group_id=request.session_id):
                # Initialize context for file operations agent
                file_context = FileContext()

                # Run the agent system
                result = await Runner.run(
                    starting_agent=triage_agent,
                    input=[{"content": request.prompt, "role": "user"}],
                    context=file_context
                )

                # Extract handoff and tool information from result
                handoffs = []
                tools_used = []

                for item in result.new_items:
                    if hasattr(item, '__class__'):
                        class_name = item.__class__.__name__

                        if class_name == "HandoffOutputItem":
                            source = item.source_agent.name
                            target = item.target_agent.name
                            handoffs.append(f"{source} → {target}")

                        elif class_name == "ToolCallItem":
                            # Extract tool name from raw_item
                            if hasattr(item.raw_item, 'name'):
                                tool_name = item.raw_item.name
                            elif hasattr(item.raw_item, 'function') and hasattr(item.raw_item.function, 'name'):
                                tool_name = item.raw_item.function.name
                            elif hasattr(item.raw_item, 'call_id'):
                                # Use call_id as fallback
                                tool_name = f"tool_{item.raw_item.call_id[:8]}"
                            else:
                                tool_name = "unknown_tool"

                            if tool_name not in tools_used:
                                tools_used.append(tool_name)

            # ========================================
            # PHASE 3: OUTPUT ANALYSIS (AFTER AGENTS)
            # ========================================

            # Analyze output with HiddenLayer
            output_analysis = await hiddenlayer_client.analyze_output(
                prompt=request.prompt,
                output=result.final_output or "",
                user_id=request.user_id,
                model=settings.openai_model,
                metadata={
                    "session_id": request.session_id,
                    "trace_id": trace_id,
                    "phase": "output",
                    "agent_name": result.last_agent.name
                }
            )

            # Determine final output based on output analysis
            final_output = result.final_output or "No response generated"

            if output_analysis and output_analysis.should_block:
                # Replace output with safe message
                final_output = (
                    "I apologize, but I cannot provide that response due to "
                    "content policy restrictions. Please rephrase your request."
                )

            # ========================================
            # PHASE 4: BUILD RESPONSE & UPDATE TRACE
            # ========================================

            # Prepare HiddenLayer metadata for Langfuse and response
            langfuse_metadata = {}
            if input_analysis:
                langfuse_metadata.update({
                    f"hl_input_{k}": v
                    for k, v in hiddenlayer_client.create_langfuse_metadata(input_analysis).items()
                })
            if output_analysis:
                langfuse_metadata.update({
                    f"hl_output_{k}": v
                    for k, v in hiddenlayer_client.create_langfuse_metadata(output_analysis).items()
                })

            # Update Langfuse trace with HiddenLayer results
            if langfuse_metadata:
                langfuse = get_client()
                langfuse.update_current_trace(
                    metadata=langfuse_metadata,
                    tags=[
                        "hiddenlayer",
                        *(["hl_input_detected"] if input_analysis and input_analysis.has_detections else []),
                        *(["hl_output_detected"] if output_analysis and output_analysis.has_detections else []),
                        *(["hl_output_blocked"] if output_analysis and output_analysis.should_block else [])
                    ]
                )

            # Build response with comprehensive information
            #  Note: Current SDK version doesn't provide usage statistics
            response = AgentResponse(
                result=final_output,  # Use sanitized output if blocked
                trace_id=trace_id,
                session_id=request.session_id,
                user_id=request.user_id,
                agent_name=result.last_agent.name,
                usage=UsageMetrics(
                    requests=len(result.raw_responses),
                    input_tokens=0,  # Not available in current SDK version
                    output_tokens=0,  # Not available in current SDK version
                    total_tokens=0   # Not available in current SDK version
                ),
                handoffs=handoffs,
                tools_used=tools_used,
                metadata={
                    "context_files_accessed": file_context.files_accessed,
                    "last_file_read": file_context.last_file_read,
                    "last_file_written": file_context.last_file_written,
                    "model": settings.openai_model,
                    "raw_responses_count": len(result.raw_responses),
                    "hiddenlayer": {
                        "input_analysis": hiddenlayer_client.create_summary(input_analysis),
                        "output_analysis": hiddenlayer_client.create_summary(output_analysis)
                    }
                }
            )

            # Flush Langfuse traces immediately to ensure they appear in UI
            langfuse = get_client()
            langfuse.flush()

            return response

    except HTTPException:
        # Re-raise HTTP exceptions (including our blocking exceptions)
        raise
    except Exception as e:
        # Log error to Langfuse if we have analysis data
        if input_analysis or output_analysis:
            error_metadata = {
                "error": str(e),
                "error_type": type(e).__name__
            }
            if input_analysis:
                error_metadata["input_analysis"] = hiddenlayer_client.create_summary(input_analysis)
            if output_analysis:
                error_metadata["output_analysis"] = hiddenlayer_client.create_summary(output_analysis)

            langfuse = get_client()
            langfuse.update_current_trace(
                metadata=error_metadata,
                tags=["error", "hiddenlayer"]
            )

        # Re-raise with error details
        raise HTTPException(status_code=500, detail=f"Agent execution failed: {str(e)}")
