# Multi-Agent System Architecture with Observability

## Overview

This is a production-grade multi-agent system built with FastAPI and OpenAI Agents SDK, featuring comprehensive observability through Langfuse and optional security analysis via HiddenLayer. The system implements a triage-specialist pattern where a triage agent routes user requests to specialized agents.

## Core Components

### 1. Agent System (OpenAI Agents SDK)
- **Triage Agent**: Entry point that analyzes requests and delegates to specialists
- **Specialist Agents**:
  - Weather Agent: Provides weather information
  - Data Analyst Agent: Analyzes data from SQLite database
  - File Manager Agent: Handles file operations with stateful context
  - Research Assistant Agent: General research and Q&A

### 2. Observability Stack (Langfuse)
- **Langfuse SDK v3.10.5**: Core observability client
- **OpenInference Instrumentation**: Auto-captures OpenAI Agents SDK operations
- **OpenTelemetry (OTLP)**: Transport layer for spans to Langfuse

### 3. Security Layer (HiddenLayer - Optional)
- **Input Analysis**: Pre-execution threat detection
- **Output Analysis**: Post-execution content validation
- **Real-time Blocking**: API-driven security decisions

## Architecture Diagrams

### Architecture A: HiddenLayer Disabled (Optimal for Observability)

```
┌─────────────────────────────────────────────────────────────────┐
│                        FastAPI Application                       │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                    /chat Endpoint                          │ │
│  │                 @observe(name="multi_agent_chat")          │ │
│  └────────────────────────────────────────────────────────────┘ │
│                              │                                    │
│                              ▼                                    │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │            propagate_attributes() Context                  │ │
│  │    (Sets user_id, session_id, metadata, tags)             │ │
│  │                                                            │ │
│  │   ┌────────────────────────────────────────────────────┐  │ │
│  │   │     agent_trace("Agent Execution") Context         │  │ │
│  │   │                                                    │  │ │
│  │   │   ┌─────────────────────────────────────────┐    │  │ │
│  │   │   │    Runner.run(triage_agent, input)      │    │  │ │
│  │   │   │                                         │    │  │ │
│  │   │   │  ┌────────────────────────────────┐   │    │  │ │
│  │   │   │  │    Triage Agent Analysis       │   │    │  │ │
│  │   │   │  │  (Determines which specialist) │   │    │  │ │
│  │   │   │  └────────────────────────────────┘   │    │  │ │
│  │   │   │           │                            │    │  │ │
│  │   │   │           ▼                            │    │  │ │
│  │   │   │  ┌────────────────────────────────┐   │    │  │ │
│  │   │   │  │   Handoff to Specialist        │   │    │  │ │
│  │   │   │  │   (Weather/Data/File/Research) │   │    │  │ │
│  │   │   │  └────────────────────────────────┘   │    │  │ │
│  │   │   │           │                            │    │  │ │
│  │   │   │           ▼                            │    │  │ │
│  │   │   │  ┌────────────────────────────────┐   │    │  │ │
│  │   │   │  │   Specialist Agent Execution   │   │    │  │ │
│  │   │   │  │   (Uses tools, calls LLM)      │   │    │  │ │
│  │   │   │  └────────────────────────────────┘   │    │  │ │
│  │   │   └─────────────────────────────────────────┘    │  │ │
│  │   └────────────────────────────────────────────────────┘  │ │
│  └────────────────────────────────────────────────────────────┘ │
│                              │                                    │
│                              ▼                                    │
│                    Return AgentResponse                           │
└─────────────────────────────────────────────────────────────────┘
                               │
                               │ (OTLP Spans)
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                      OpenInference Layer                         │
│          (OpenAIAgentsInstrumentor - Auto-instrumentation)       │
│                                                                   │
│  Captures ALL agent operations as OpenTelemetry spans:           │
│  - Agent runs                                                    │
│  - LLM API calls (requests/responses)                            │
│  - Tool invocations                                              │
│  - Handoffs between agents                                       │
│                                                                   │
│  Environment Configuration:                                      │
│  OTEL_EXPORTER_OTLP_ENDPOINT = {LANGFUSE_URL}/api/public/otel   │
│  OTEL_EXPORTER_OTLP_HEADERS = Authorization=Basic {auth}        │
└─────────────────────────────────────────────────────────────────┘
                               │
                               │ (OTLP/HTTP)
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Langfuse Platform v3.127.0                    │
│              (Cloud or self-hosted instance)                     │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                     Trace Structure                       │   │
│  │                                                          │   │
│  │  📊 multi_agent_chat (from @observe decorator)          │   │
│  │    └─ 🤖 Agent Execution (from agent_trace)             │   │
│  │         ├─ 🔄 Agent run: 'Triage Agent'                 │   │
│  │         │    └─ 🧠 Responses API with 'gpt-4o-mini'     │   │
│  │         │                                                │   │
│  │         └─ 🔄 Agent run: 'Weather Agent'                │   │
│  │              ├─ 🧠 Responses API with 'gpt-4o-mini'     │   │
│  │              ├─ 🔧 Function: get_weather                │   │
│  │              └─ 🧠 Responses API with 'gpt-4o-mini'     │   │
│  │                                                          │   │
│  │  ✅ Full span hierarchy visible                         │   │
│  │  ✅ Token usage tracked                                 │   │
│  │  ✅ Latency per operation                               │   │
│  │  ✅ User/Session IDs propagated                         │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘

**Result**: Complete observability with detailed span tree showing all agent
operations, LLM calls, and tool usage.
```

### Architecture B: HiddenLayer Enabled (Security with Observability Impact)

```
┌─────────────────────────────────────────────────────────────────┐
│                        FastAPI Application                       │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                    /chat Endpoint                          │ │
│  │                 @observe(name="multi_agent_chat")          │ │
│  └────────────────────────────────────────────────────────────┘ │
│                              │                                    │
│                              ▼                                    │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │          PHASE 1: INPUT ANALYSIS (HiddenLayer)            │ │
│  │                                                            │ │
│  │  await hiddenlayer_client.analyze_input(prompt, ...)      │ │
│  │         │                                                  │ │
│  │         ├─ HTTP POST to HiddenLayer API (prod-eu)         │ │
│  │         │  Endpoint: /detection/v1/interactions           │ │
│  │         │                                                  │ │
│  │         ├─ Returns: {evaluation.action: "Allow"|"Block"}  │ │
│  │         │                                                  │ │
│  │         └─ If "Block": Raise HTTPException(400)           │ │
│  │            If "Allow": Continue to agent execution         │ │
│  └────────────────────────────────────────────────────────────┘ │
│                              │                                    │
│                              ▼                                    │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │            propagate_attributes() Context                  │ │
│  │    (Sets user_id, session_id, metadata, tags)             │ │
│  │                                                            │ │
│  │   ┌────────────────────────────────────────────────────┐  │ │
│  │   │  ⚠️ ISSUE: propagate_attributes() creates async   │  │ │
│  │   │  context that interferes with OpenInference span   │  │ │
│  │   │  instrumentation when HiddenLayer is enabled       │  │ │
│  │   │                                                    │  │ │
│  │   │   agent_trace("Agent Execution") Context          │  │ │
│  │   │                                                    │  │ │
│  │   │      Runner.run(triage_agent, input)              │  │ │
│  │   │        (Agent execution happens here)             │  │ │
│  │   └────────────────────────────────────────────────────┘  │ │
│  └────────────────────────────────────────────────────────────┘ │
│                              │                                    │
│                              ▼                                    │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │         PHASE 3: OUTPUT ANALYSIS (HiddenLayer)            │ │
│  │                                                            │ │
│  │  await hiddenlayer_client.analyze_output(prompt,          │ │
│  │                                          output, ...)      │ │
│  │         │                                                  │ │
│  │         ├─ HTTP POST to HiddenLayer API (prod-eu)         │ │
│  │         │                                                  │ │
│  │         ├─ Returns: {evaluation.action: "Allow"|"Block"}  │ │
│  │         │                                                  │ │
│  │         └─ If "Block": Sanitize output with safe message  │ │
│  │            If "Allow": Return original agent output        │ │
│  └────────────────────────────────────────────────────────────┘ │
│                              │                                    │
│                              ▼                                    │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │    Update Langfuse trace with HiddenLayer metadata        │ │
│  │    - Input analysis event_id, threat_level, detections    │ │
│  │    - Output analysis event_id, threat_level, detections   │ │
│  │    - Tags: ["hiddenlayer", "hl_input_detected", ...]      │ │
│  └────────────────────────────────────────────────────────────┘ │
│                              │                                    │
│                              ▼                                    │
│                    Return AgentResponse                           │
└─────────────────────────────────────────────────────────────────┘
                               │
                               │ (⚠️ Spans not properly captured)
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                      OpenInference Layer                         │
│          (OpenAIAgentsInstrumentor - Auto-instrumentation)       │
│                                                                   │
│  ⚠️ ISSUE: When HiddenLayer is enabled, the async HTTP calls    │
│  to HiddenLayer API create context switches that interfere      │
│  with OpenTelemetry's async context propagation.                │
│                                                                   │
│  Result: OpenInference instrumentation sees agent operations    │
│  but cannot properly nest them as child spans under the         │
│  @observe decorator's trace.                                    │
│                                                                   │
│  Spans are created but may be:                                  │
│  - Sent as separate traces instead of nested spans             │
│  - Lost due to context propagation issues                       │
│  - Not properly linked to parent trace                          │
└─────────────────────────────────────────────────────────────────┘
                               │
                               │ (OTLP/HTTP - incomplete)
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Langfuse Platform v3.127.0                    │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                  Trace Structure (Degraded)              │   │
│  │                                                          │   │
│  │  📊 multi_agent_chat (from @observe decorator)          │   │
│  │    │                                                     │   │
│  │    └─ ⚠️ No child spans visible                         │   │
│  │                                                          │   │
│  │  ❌ Agent execution details missing                      │   │
│  │  ❌ LLM API calls not shown                             │   │
│  │  ❌ Tool invocations not visible                        │   │
│  │  ❌ Handoffs not tracked                                │   │
│  │                                                          │   │
│  │  ✅ HiddenLayer metadata present in trace:              │   │
│  │     - hl_input_hiddenlayer_event_id                     │   │
│  │     - hl_input_hiddenlayer_threat_level                 │   │
│  │     - hl_output_hiddenlayer_event_id                    │   │
│  │                                                          │   │
│  │  ⚠️ Only top-level trace visible, no span hierarchy     │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                               │
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│              HiddenLayer API (prod-eu)                           │
│              https://api.hiddenlayer.ai                          │
│                                                                   │
│  Separate security telemetry stored in HiddenLayer platform:    │
│  - Input/Output analysis events                                 │
│  - Threat detections by detector type                           │
│  - Evaluation actions (Allow/Block/Alert)                       │
│  - Framework mappings (OWASP, MITRE)                            │
└─────────────────────────────────────────────────────────────────┘

**Result**: Security analysis works, but observability is degraded. Only
top-level trace visible, missing detailed agent execution spans.
```

## Technical Details

### Observability Implementation

#### Langfuse v3 SDK (@observe decorator)
```python
@app.post("/chat")
@observe(name="multi_agent_chat")  # Creates top-level trace
async def chat(request: AgentRequest):
    with propagate_attributes(
        user_id=request.user_id,
        session_id=request.session_id,
        metadata=request.metadata,
        tags=["multi-agent", "triage"]
    ):
        # Propagates attributes to all child spans
        with agent_trace("Agent Execution", group_id=request.session_id):
            result = await Runner.run(starting_agent=triage_agent, ...)
```

#### OpenInference Instrumentation (Auto-instrumentation)
```python
# Set environment variables BEFORE importing
os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = f"{LANGFUSE_URL}/api/public/otel"
os.environ["OTEL_EXPORTER_OTLP_HEADERS"] = f"Authorization=Basic {auth}"

# Auto-instruments OpenAI Agents SDK
OpenAIAgentsInstrumentor().instrument()
```

**What OpenInference captures automatically:**
- `Agent run: '{agent_name}'` - Each agent execution
- `Responses API with '{model}'` - LLM API calls with token usage
- `Function: {tool_name}` - Tool invocations
- Handoff operations between agents

### HiddenLayer Integration

#### Dual-Phase Analysis
```python
# Phase 1: Input Analysis (before agent execution)
input_analysis = await hiddenlayer_client.analyze_input(
    prompt=request.prompt,
    user_id=request.user_id,
    model=settings.openai_model
)

if input_analysis and input_analysis.should_block:
    raise HTTPException(400, detail="Request blocked by security policy")

# Phase 2: Agent Execution
result = await Runner.run(starting_agent=triage_agent, ...)

# Phase 3: Output Analysis (after agent execution)
output_analysis = await hiddenlayer_client.analyze_output(
    prompt=request.prompt,
    output=result.final_output,
    user_id=request.user_id,
    model=settings.openai_model
)

if output_analysis and output_analysis.should_block:
    final_output = "I apologize, but I cannot provide that response..."
```

#### API Communication
```python
# Request format to HiddenLayer API
{
    "metadata": {
        "model": "gpt-4o-mini",
        "requester_id": "user_123",
        "provider": "openai"
    },
    "input": {
        "messages": [{"role": "user", "content": "..."}]
    },
    "output": {  # Only for output analysis
        "messages": [{"role": "assistant", "content": "..."}]
    }
}

# Response from HiddenLayer API
{
    "metadata": {
        "event_id": "6fb26aa1-45c1-43f1-9a3a-7f5f5983c265",
        "analyzed_at": "2025-12-07T14:58:41.970131Z"
    },
    "analysis": [
        {
            "name": "prompt_injection",
            "phase": "input",
            "detected": true,
            "findings": {...}
        }
    ],
    "evaluation": {
        "action": "Block",  # Or "Allow", "Alert"
        "threat_level": "High"
    }
}
```

## Known Issue: HiddenLayer + OpenInference Compatibility

### The Problem

When HiddenLayer is enabled, OpenInference spans are not properly captured in Langfuse. This is a **context propagation issue** in Python's async execution model.

### Root Cause Analysis

1. **Async Context Switches**: HiddenLayer makes async HTTP calls to an external API
2. **Context Loss**: These async operations create context switches that break OpenTelemetry's context propagation
3. **Span Orphaning**: OpenInference creates spans, but they lose their parent-child relationship with the `@observe` trace

### Evidence

- **With HiddenLayer disabled**: Full span tree visible in Langfuse (Architecture A)
- **With HiddenLayer enabled**: Only top-level trace visible, no child spans (Architecture B)
- **HiddenLayer functionality**: Works perfectly, security analysis completes as expected
- **Langfuse metadata**: HiddenLayer results ARE captured in trace metadata, just not the agent spans

### Why This Happens

The issue is specific to how Python's `asyncio` handles context variables across async boundaries:

```python
# This works - no async HTTP in between
with propagate_attributes(...):
    result = await Runner.run(...)  # ✅ Spans properly nested

# This breaks - async HTTP call before agent execution
input_analysis = await http_call_to_hiddenlayer()  # ⚠️ Context switch
with propagate_attributes(...):
    result = await Runner.run(...)  # ❌ Spans orphaned
```

### Potential Solutions (Not Yet Implemented)

#### Option 1: Run HiddenLayer Analysis in Background
```python
# Start HiddenLayer analysis without awaiting
input_task = asyncio.create_task(hiddenlayer_client.analyze_input(...))

# Run agent execution
with propagate_attributes(...):
    result = await Runner.run(...)

# Wait for HiddenLayer result after
input_analysis = await input_task
```

**Pros**: Maintains span hierarchy
**Cons**: Input blocking happens after agent execution (security delay)

#### Option 2: Manual Span Creation for HiddenLayer
```python
from opentelemetry import trace

tracer = trace.get_tracer(__name__)
with tracer.start_as_current_span("hiddenlayer_input_analysis"):
    input_analysis = await hiddenlayer_client.analyze_input(...)

# Continue with agent execution
with propagate_attributes(...):
    result = await Runner.run(...)
```

**Pros**: Explicitly tracks HiddenLayer as a span
**Cons**: Requires manual instrumentation, may still have context issues

#### Option 3: Use Synchronous Context Manager
```python
# Ensure context is preserved across async boundaries
from contextvars import copy_context

ctx = copy_context()
input_analysis = await ctx.run(hiddenlayer_client.analyze_input, ...)
```

**Pros**: Preserves context across async calls
**Cons**: May impact performance, requires testing

#### Option 4: Separate Tracing Strategies
Keep HiddenLayer and OpenInference traces separate:
- HiddenLayer creates its own trace IDs (already happening)
- Link them via correlation IDs in metadata
- View them separately in Langfuse and HiddenLayer platforms

**Pros**: Each system works independently
**Cons**: No unified view of security + agent execution

## Current Recommendation

**For production deployments:**
- **Observability priority**: Disable HiddenLayer (`HIDDENLAYER_ENABLED=false`) to get full span visibility
- **Security priority**: Enable HiddenLayer (`HIDDENLAYER_ENABLED=true`) and accept degraded observability

**For development:**
- Keep HiddenLayer disabled to leverage full observability during agent development
- Enable HiddenLayer only for security testing

## Configuration

### Environment Variables

```bash
# Langfuse Configuration
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com  # or your self-hosted URL
LANGFUSE_OTLP_ENABLED=true  # Required for spans

# HiddenLayer Configuration
HIDDENLAYER_ENABLED=false   # Set to true to enable security (degrades spans)
HIDDENLAYER_CLIENT_ID=...
HIDDENLAYER_CLIENT_SECRET=...
HIDDENLAYER_ENVIRONMENT=prod-eu
HIDDENLAYER_ANALYZE_INPUT=true
HIDDENLAYER_ANALYZE_OUTPUT=true
HIDDENLAYER_FAIL_OPEN=true  # Continue on HiddenLayer API errors
```

### Key Files

- `app/main.py` - Main application with `@observe` decorator and `propagate_attributes()`
- `app/observability.py` - OpenInference instrumentation setup
- `app/security/hiddenlayer_client.py` - HiddenLayer API client
- `app/config.py` - Configuration management
- `.env` - Environment variables

## Observability Features

### What You See in Langfuse (HiddenLayer Disabled)

1. **Traces** - One per API request
2. **Spans** - Hierarchical tree showing:
   - Endpoint invocation (`multi_agent_chat`)
   - Agent execution wrapper
   - Individual agent runs (Triage, Weather, etc.)
   - LLM API calls with token counts
   - Tool invocations
   - Handoffs between agents
3. **Metadata** - User ID, session ID, custom tags
4. **Metrics** - Token usage, latency, costs per operation

### What You See in Langfuse (HiddenLayer Enabled)

1. **Traces** - One per API request (top-level only)
2. **Spans** - None (issue described above)
3. **Metadata** - Includes:
   - User ID, session ID, tags
   - HiddenLayer input analysis (event_id, threat_level, detections)
   - HiddenLayer output analysis (event_id, threat_level, detections)
4. **Metrics** - Limited to request-level only

## Security Features (HiddenLayer)

### Input Analysis
- **Prompt Injection Detection** - OWASP LLM01, MITRE AML.T0051
- **Jailbreak Attempts** - Advanced prompt manipulation
- **Malicious Instructions** - Harmful command injection

### Output Analysis
- **Content Policy Violations** - MITRE AML.T0048 (External Harms)
- **Data Leakage** - PII, credentials, sensitive information
- **Toxic Content** - Harmful, offensive, or inappropriate responses

### Threat Actions
- **Block** - Request/response rejected with HTTP 400/sanitized output
- **Alert** - Logged but allowed to proceed
- **Allow** - No threats detected

## Performance Considerations

| Scenario | Latency Overhead | Observability Quality | Security Coverage |
|----------|------------------|----------------------|-------------------|
| HiddenLayer Disabled | ~0ms | ⭐⭐⭐⭐⭐ Full spans | ❌ No security |
| HiddenLayer Enabled | ~100-200ms | ⭐ Top-level only | ✅ Full security |

## Troubleshooting

### No Spans Appearing (HiddenLayer Disabled)

1. Check `LANGFUSE_OTLP_ENABLED=true` in `.env`
2. Verify environment variables are set before imports:
   ```python
   os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = f"{LANGFUSE_URL}/api/public/otel"
   os.environ["OTEL_EXPORTER_OTLP_HEADERS"] = f"Authorization=Basic {auth}"
   ```
3. Confirm OpenInference instrumentation is called:
   ```python
   OpenAIAgentsInstrumentor().instrument()
   ```
4. Check Langfuse version: Must be v3.10.5+ (`uv pip list | grep langfuse`)

### No Spans Appearing (HiddenLayer Enabled)

This is the known issue. Options:
- Disable HiddenLayer for full observability
- Keep HiddenLayer enabled and accept trace-level-only visibility
- View HiddenLayer security events separately in HiddenLayer platform

### HiddenLayer Blocking Everything

- Check `HIDDENLAYER_FAIL_OPEN=true` to allow requests on API errors
- Review ruleset configuration in HiddenLayer platform
- Examine `evaluation.action` in response to understand blocking decisions

## Future Enhancements

1. **Resolve Context Propagation Issue** - Fix HiddenLayer + OpenInference compatibility
2. **Parallel Analysis** - Run HiddenLayer analysis concurrently with agent execution
3. **Custom Span Creation** - Manually instrument HiddenLayer calls as spans
4. **Unified Dashboard** - Correlate HiddenLayer security events with Langfuse traces
5. **Streaming Support** - Add streaming responses with progressive security validation

## References

- [Langfuse Documentation](https://langfuse.com/docs)
- [OpenAI Agents SDK](https://github.com/openai/openai-agents-sdk)
- [OpenInference Instrumentation](https://github.com/Arize-ai/openinference)
- [HiddenLayer Interactions API](https://docs.hiddenlayer.com/)
- [OpenTelemetry Python](https://opentelemetry.io/docs/instrumentation/python/)
