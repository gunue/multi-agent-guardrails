# HiddenLayer SDK Integration with OpenAI Agents SDK
## Technical Deep Dive: How Security Analysis Fits Into Agent Execution

---

## Table of Contents
1. [Integration Overview](#integration-overview)
2. [Component Architecture](#component-architecture)
3. [SDK Initialization Flow](#sdk-initialization-flow)
4. [Request Lifecycle with Diagrams](#request-lifecycle-with-diagrams)
5. [API Communication Details](#api-communication-details)
6. [Data Transformation Pipeline](#data-transformation-pipeline)
7. [Integration Points in Code](#integration-points-in-code)
8. [Performance and Async Behavior](#performance-and-async-behavior)
9. [Error Handling and Fail-Open](#error-handling-and-fail-open)
10. [Observability Integration](#observability-integration)

---

## Integration Overview

### High-Level Relationship

```
┌──────────────────────────────────────────────────────────────────┐
│                         APPLICATION LAYER                         │
│                         (FastAPI app/main.py)                     │
│                                                                    │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                                                            │ │
│  │  HiddenLayer SDK Client                OpenAI Agents SDK  │ │
│  │  (Security Analysis)                   (Agent Execution)  │ │
│  │                                                            │ │
│  │  ┌──────────────────┐                 ┌─────────────────┐│ │
│  │  │  HiddenLayer     │                 │   Runner.run()  ││ │
│  │  │  - analyze_input │    Sequential   │   - Triage      ││ │
│  │  │  - analyze_output│    Integration  │   - Specialist  ││ │
│  │  └──────────────────┘                 │   - Tools       ││ │
│  │          │                             └─────────────────┘│ │
│  │          │                                     │           │ │
│  │          ▼                                     ▼           │ │
│  │  External API Call                    OpenAI API Calls    │ │
│  │  (api.hiddenlayer.ai)                 (api.openai.com)   │ │
│  └────────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────┘
```

**Key Integration Pattern**:
- HiddenLayer operates as a **pre-processor** (input) and **post-processor** (output)
- OpenAI Agents SDK operates as the **main execution engine**
- They are **loosely coupled** - neither SDK knows about the other
- Integration logic lives in **application layer** (FastAPI endpoint)

---

## Component Architecture

### SDK Dependencies and Versions

```
┌─────────────────────────────────────────────────────────────────┐
│                        Python Application                        │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ FastAPI Framework                                          │ │
│  │ - Async request handling                                   │ │
│  │ - Lifespan context management                              │ │
│  └────────────────────────────────────────────────────────────┘ │
│                           │                                       │
│                           ▼                                       │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │              Application Dependencies                        ││
│  │                                                              ││
│  │  ┌──────────────────────────────────────────────────────┐  ││
│  │  │ hiddenlayer-sdk >= 3.2.0                             │  ││
│  │  │                                                      │  ││
│  │  │ from hiddenlayer import HiddenLayer                 │  ││
│  │  │                                                      │  ││
│  │  │ Features:                                            │  ││
│  │  │ - OAuth2 client credentials authentication         │  ││
│  │  │ - Interactions API client                           │  ││
│  │  │ - Environment configuration (prod-eu)               │  ││
│  │  │ - Synchronous/async support                         │  ││
│  │  └──────────────────────────────────────────────────────┘  ││
│  │                                                              ││
│  │  ┌──────────────────────────────────────────────────────┐  ││
│  │  │ OpenAI Agents SDK (agents package)                   │  ││
│  │  │                                                      │  ││
│  │  │ from agents import Agent, Runner, function_tool     │  ││
│  │  │                                                      │  ││
│  │  │ Features:                                            │  ││
│  │  │ - Agent definition and orchestration                │  ││
│  │  │ - Tool function decorators                          │  ││
│  │  │ - Handoff management                                │  ││
│  │  │ - Context propagation (RunContextWrapper)           │  ││
│  │  │ - OpenAI API integration                            │  ││
│  │  └──────────────────────────────────────────────────────┘  ││
│  │                                                              ││
│  │  ┌──────────────────────────────────────────────────────┐  ││
│  │  │ langfuse >= 3.10.5                                   │  ││
│  │  │                                                      │  ││
│  │  │ from langfuse import observe, propagate_attributes  │  ││
│  │  │                                                      │  ││
│  │  │ Features:                                            │  ││
│  │  │ - Trace and span tracking                           │  ││
│  │  │ - Metadata enrichment                               │  ││
│  │  │ - Context propagation                               │  ││
│  │  └──────────────────────────────────────────────────────┘  ││
│  │                                                              ││
│  │  ┌──────────────────────────────────────────────────────┐  ││
│  │  │ openinference-instrumentation-openai-agents          │  ││
│  │  │                                                      │  ││
│  │  │ from openinference.instrumentation.openai_agents    │  ││
│  │  │   import OpenAIAgentsInstrumentor                   │  ││
│  │  │                                                      │  ││
│  │  │ Features:                                            │  ││
│  │  │ - Auto-instrumentation of OpenAI Agents SDK         │  ││
│  │  │ - OTLP span generation                              │  ││
│  │  └──────────────────────────────────────────────────────┘  ││
│  └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
```

### Custom Integration Layer

```
app/
├── main.py                          # FastAPI application
│   └── Orchestrates HiddenLayer + OpenAI Agents
│
├── security/
│   ├── __init__.py
│   └── hiddenlayer_client.py       # HiddenLayer SDK wrapper
│       ├── HiddenLayerClient       # Singleton wrapper
│       ├── ThreatDetection         # Data model
│       └── HiddenLayerResult       # Data model
│
├── agents/
│   ├── triage.py                   # OpenAI Agent
│   ├── weather.py                  # OpenAI Agent
│   ├── data_analyst.py             # OpenAI Agent
│   ├── file_manager.py             # OpenAI Agent
│   └── research.py                 # OpenAI Agent
│
├── tools/
│   ├── weather.py                  # @function_tool decorated
│   ├── database.py                 # @function_tool decorated
│   └── file_operations.py          # @function_tool decorated
│
├── observability.py
│   └── OpenInference instrumentation setup
│
└── config.py
    └── Settings (Pydantic)
```

---

## SDK Initialization Flow

### Startup Sequence Diagram

```
Application Startup
        │
        ├─────────────────────────────────────────────────────────┐
        │                                                           │
        ▼                                                           ▼
┌──────────────────┐                                   ┌──────────────────┐
│  Load Settings   │                                   │  Initialize      │
│  from .env       │                                   │  Observability   │
│                  │                                   │                  │
│  - LANGFUSE_*    │                                   │  - Set OTEL env  │
│  - OPENAI_*      │                                   │  - OpenInference │
│  - HIDDENLAYER_* │                                   │    instrumentation│
└──────────────────┘                                   └──────────────────┘
        │                                                           │
        ▼                                                           │
┌─────────────────────────────────────────────────────────────────┴──┐
│                    FastAPI Lifespan Context                         │
│                    @asynccontextmanager                             │
│                    async def lifespan(app):                         │
└─────────────────────────────────────────────────────────────────────┘
        │
        ├──────────────────────┬──────────────────────┬──────────────────┐
        │                      │                      │                  │
        ▼                      ▼                      ▼                  ▼
┌──────────────┐   ┌────────────────────┐   ┌──────────────┐   ┌──────────┐
│ Initialize   │   │ Initialize         │   │ Import       │   │ Setup    │
│ Langfuse     │   │ HiddenLayer        │   │ Agents       │   │ Database │
│              │   │                    │   │              │   │          │
│ get_client() │   │ hiddenlayer_client │   │ triage_agent │   │ (async)  │
│              │   │ .initialize()      │   │ specialists  │   │          │
└──────────────┘   └────────────────────┘   └──────────────┘   └──────────┘
        │                      │                      │                  │
        │                      ▼                      │                  │
        │          ┌─────────────────────────┐       │                  │
        │          │ HiddenLayer SDK Setup   │       │                  │
        │          │                         │       │                  │
        │          │ client = HiddenLayer(   │       │                  │
        │          │   client_id=...,        │       │                  │
        │          │   client_secret=...,    │       │                  │
        │          │   environment="prod-eu" │       │                  │
        │          │ )                       │       │                  │
        │          │                         │       │                  │
        │          │ OAuth2 Token Request:   │       │                  │
        │          │ POST /oauth/token       │       │                  │
        │          │ grant_type=client_      │       │                  │
        │          │   credentials           │       │                  │
        │          └─────────────────────────┘       │                  │
        │                      │                      │                  │
        ▼                      ▼                      ▼                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      Application Ready                                   │
│                      /chat endpoint available                            │
└─────────────────────────────────────────────────────────────────────────┘
```

### Initialization Code Flow

**File: app/main.py (lines 38-67)**

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - startup and shutdown."""

    # 1. Initialize observability
    init_langfuse()
    init_openinference()

    # 2. Initialize HiddenLayer SDK
    hiddenlayer_client.initialize(settings)
    if settings.hiddenlayer_enabled:
        print(f"✓ HiddenLayer initialized: {settings.hiddenlayer_environment}")

    # 3. Setup database
    await setup_database()

    # 4. Application ready
    yield

    # 5. Shutdown: Flush Langfuse
    langfuse_client = get_client()
    langfuse_client.flush()
```

**File: app/security/hiddenlayer_client.py (lines 63-100)**

```python
class HiddenLayerClient:
    """Singleton client for HiddenLayer Interactions API."""

    def initialize(self, settings: Settings) -> None:
        """Initialize HiddenLayer SDK client."""

        if self._client is not None:
            return  # Already initialized

        self._config = settings

        # Check if enabled
        if not settings.hiddenlayer_enabled:
            logger.info("HiddenLayer integration is disabled")
            return

        # Validate credentials
        if not settings.hiddenlayer_client_id or not settings.hiddenlayer_client_secret:
            logger.warning("HiddenLayer credentials not provided")
            return

        try:
            # Initialize HiddenLayer SDK
            self._client = HiddenLayer(
                client_id=settings.hiddenlayer_client_id,
                client_secret=settings.hiddenlayer_client_secret,
                environment=settings.hiddenlayer_environment  # "prod-eu"
            )

            # SDK handles OAuth2 token acquisition internally
            # Token is cached and auto-refreshed

            logger.info(
                f"HiddenLayer client initialized successfully "
                f"(environment: {settings.hiddenlayer_environment})"
            )

        except Exception as e:
            logger.error(f"Failed to initialize HiddenLayer client: {e}")
            if not settings.hiddenlayer_fail_open:
                raise
```

---

## Request Lifecycle with Diagrams

### Complete Request Flow: HiddenLayer + OpenAI Agents

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                          │
│                    CLIENT HTTP REQUEST                                   │
│                    POST /chat                                            │
│                    {                                                     │
│                      "prompt": "What's the weather in SF?",              │
│                      "user_id": "user_123",                              │
│                      "session_id": "session_abc"                         │
│                    }                                                     │
│                                                                          │
└────────────────────────────────────────┬───────────────────────────────┘
                                         │
                                         ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    FASTAPI ENDPOINT                                      │
│                    @observe(name="multi_agent_chat")                     │
│                    async def chat(request: AgentRequest)                 │
└─────────────────────────────────────────────────────────────────────────┘
                                         │
                                         │
        ┌────────────────────────────────┴───────────────────────────────┐
        │                                                                 │
        ▼                                                                 │
┌─────────────────────────────────────────────────────────────┐          │
│         PHASE 1: INPUT ANALYSIS (HiddenLayer SDK)           │          │
│                                                              │          │
│  hiddenlayer_client.analyze_input()                         │          │
│       │                                                      │          │
│       ├─ 1. Format request for HiddenLayer API              │          │
│       │    {                                                 │          │
│       │      "metadata": {                                   │          │
│       │        "model": "gpt-4o-mini",                       │          │
│       │        "requester_id": "user_123",                   │          │
│       │        "provider": "openai"                          │          │
│       │      },                                              │          │
│       │      "input": {                                      │          │
│       │        "messages": [                                 │          │
│       │          {"role": "user", "content": "What's..."}    │          │
│       │        ]                                             │          │
│       │      }                                               │          │
│       │    }                                                 │          │
│       │                                                      │          │
│       ├─ 2. Call HiddenLayer API                            │          │
│       │    response = self._client.interactions.analyze(**) │          │
│       │                                                      │          │
│       │    ┌──────────────────────────────────────────┐    │          │
│       │    │  HiddenLayer SDK Internal Flow:         │    │          │
│       │    │                                          │    │          │
│       │    │  a. Get OAuth2 token (cached)           │    │          │
│       │    │  b. POST https://api.hiddenlayer.ai/    │    │          │
│       │    │       detection/v1/interactions          │    │          │
│       │    │  c. Receive response with evaluation    │    │          │
│       │    └──────────────────────────────────────────┘    │          │
│       │                                                      │          │
│       ├─ 3. Parse API response                              │          │
│       │    result = self._parse_response(response, "input") │          │
│       │                                                      │          │
│       │    Returns: HiddenLayerResult(                      │          │
│       │      event_id="6fb26aa1...",                        │          │
│       │      evaluation_action="Allow",  # or "Block"       │          │
│       │      has_detections=False,                          │          │
│       │      threat_level="none",                           │          │
│       │      should_block=False,                            │          │
│       │      detections=[]                                  │          │
│       │    )                                                │          │
│       │                                                      │          │
│       └─ 4. Return result to chat endpoint                  │          │
│                                                              │          │
└──────────────────────────────────────────────────────────────┘          │
                         │                                                │
                         ▼                                                │
                  ┌──────────────┐                                        │
                  │ Decision     │                                        │
                  │ Point        │                                        │
                  └──────────────┘                                        │
                         │                                                │
          ┌──────────────┴──────────────┐                                │
          │                              │                                │
          ▼                              ▼                                │
   if should_block:               else:                                  │
   raise HTTPException(400)       continue to Phase 2                    │
   return immediately                                                    │
          │                              │                                │
          │                              ▼                                │
          │              ┌──────────────────────────────────────────────┐│
          │              │  PHASE 2: AGENT EXECUTION (OpenAI Agents SDK)││
          │              │                                               ││
          │              │  with propagate_attributes(...):             ││
          │              │    with agent_trace("Agent Execution", ...): ││
          │              │                                               ││
          │              │      ┌────────────────────────────────────┐  ││
          │              │      │ OpenAI Agents SDK Execution        │  ││
          │              │      │                                    │  ││
          │              │      │ result = await Runner.run(        │  ││
          │              │      │   starting_agent=triage_agent,    │  ││
          │              │      │   input=[                         │  ││
          │              │      │     {                             │  ││
          │              │      │       "role": "user",             │  ││
          │              │      │       "content": request.prompt   │  ││
          │              │      │     }                             │  ││
          │              │      │   ],                              │  ││
          │              │      │   context=file_context            │  ││
          │              │      │ )                                 │  ││
          │              │      │                                    │  ││
          │              │      │ ┌──────────────────────────────┐ │  ││
          │              │      │ │ Runner Internal Flow:        │ │  ││
          │              │      │ │                              │ │  ││
          │              │      │ │ 1. Execute triage agent     │ │  ││
          │              │      │ │    - LLM API call to OpenAI │ │  ││
          │              │      │ │    - Analyze user request   │ │  ││
          │              │      │ │    - Decide specialist      │ │  ││
          │              │      │ │                              │ │  ││
          │              │      │ │ 2. Execute handoff          │ │  ││
          │              │      │ │    - Transfer to specialist │ │  ││
          │              │      │ │                              │ │  ││
          │              │      │ │ 3. Execute specialist       │ │  ││
          │              │      │ │    - LLM API call to OpenAI │ │  ││
          │              │      │ │    - Select tools           │ │  ││
          │              │      │ │    - Execute tools          │ │  ││
          │              │      │ │    - LLM API with results   │ │  ││
          │              │      │ │    - Generate response      │ │  ││
          │              │      │ │                              │ │  ││
          │              │      │ │ 4. Return result            │ │  ││
          │              │      │ └──────────────────────────────┘ │  ││
          │              │      │                                    │  ││
          │              │      │ Returns: Result(                  │  ││
          │              │      │   final_output="Weather is...",   │  ││
          │              │      │   last_agent=weather_agent,       │  ││
          │              │      │   new_items=[handoffs, tools],    │  ││
          │              │      │   raw_responses=[...]             │  ││
          │              │      │ )                                 │  ││
          │              │      └────────────────────────────────────┘  ││
          │              │                                               ││
          │              └───────────────────────────────────────────────┘│
          │                              │                                │
          │                              ▼                                │
          │              ┌──────────────────────────────────────────────┐│
          │              │  PHASE 3: OUTPUT ANALYSIS (HiddenLayer SDK)  ││
          │              │                                               ││
          │              │  hiddenlayer_client.analyze_output()         ││
          │              │       │                                       ││
          │              │       ├─ 1. Format request                   ││
          │              │       │    {                                  ││
          │              │       │      "metadata": {...},               ││
          │              │       │      "input": {                       ││
          │              │       │        "messages": [                  ││
          │              │       │          {"role": "user", ...}        ││
          │              │       │        ]                              ││
          │              │       │      },                               ││
          │              │       │      "output": {                      ││
          │              │       │        "messages": [                  ││
          │              │       │          {                            ││
          │              │       │            "role": "assistant",       ││
          │              │       │            "content": result.final_   ││
          │              │       │                      output           ││
          │              │       │          }                            ││
          │              │       │        ]                              ││
          │              │       │      }                                ││
          │              │       │    }                                  ││
          │              │       │                                       ││
          │              │       ├─ 2. Call HiddenLayer API             ││
          │              │       │    (same as input analysis)           ││
          │              │       │                                       ││
          │              │       ├─ 3. Parse response                   ││
          │              │       │    (check evaluation.action)          ││
          │              │       │                                       ││
          │              │       └─ 4. Return result                    ││
          │              │                                               ││
          │              └───────────────────────────────────────────────┘│
          │                              │                                │
          │                              ▼                                │
          │                       ┌──────────────┐                        │
          │                       │ Decision     │                        │
          │                       │ Point        │                        │
          │                       └──────────────┘                        │
          │                              │                                │
          │               ┌──────────────┴──────────────┐                │
          │               │                              │                │
          │               ▼                              ▼                │
          │        if should_block:               else:                  │
          │        sanitize output                use original output    │
          │        final_output =                 final_output =         │
          │        "I apologize..."               result.final_output    │
          │               │                              │                │
          │               └──────────────┬───────────────┘                │
          │                              │                                │
          │                              ▼                                │
          │              ┌──────────────────────────────────────────────┐│
          │              │  PHASE 4: RESPONSE BUILDING & TRACE UPDATE   ││
          │              │                                               ││
          │              │  1. Update Langfuse trace with HL metadata   ││
          │              │     langfuse.update_current_trace(           ││
          │              │       metadata={                             ││
          │              │         "hl_input_*": ...,                   ││
          │              │         "hl_output_*": ...                   ││
          │              │       },                                     ││
          │              │       tags=["hiddenlayer", ...]              ││
          │              │     )                                        ││
          │              │                                               ││
          │              │  2. Build AgentResponse                      ││
          │              │     response = AgentResponse(                ││
          │              │       result=final_output,                   ││
          │              │       trace_id=...,                          ││
          │              │       metadata={                             ││
          │              │         "hiddenlayer": {                     ││
          │              │           "input_analysis": {...},           ││
          │              │           "output_analysis": {...}           ││
          │              │         }                                    ││
          │              │       }                                      ││
          │              │     )                                        ││
          │              │                                               ││
          │              │  3. Return HTTP 200 with response            ││
          │              │                                               ││
          │              └───────────────────────────────────────────────┘│
          │                              │                                │
          └──────────────────────────────┼────────────────────────────────┘
                                         │
                                         ▼
                         ┌──────────────────────────────┐
                         │  CLIENT RECEIVES RESPONSE    │
                         │                              │
                         │  HTTP 200 OK (or 400 if      │
                         │  blocked in Phase 1)         │
                         │                              │
                         │  {                           │
                         │    "result": "...",          │
                         │    "trace_id": "...",        │
                         │    "metadata": {             │
                         │      "hiddenlayer": {...}    │
                         │    }                         │
                         │  }                           │
                         └──────────────────────────────┘
```

### Timing Sequence Diagram

```
Client          FastAPI         HiddenLayer        OpenAI          HiddenLayer        FastAPI         Client
  │                │                │                │                  │                │                │
  │  POST /chat    │                │                │                  │                │                │
  ├───────────────>│                │                │                  │                │                │
  │                │                │                │                  │                │                │
  │                │ analyze_input  │                │                  │                │                │
  │                ├───────────────>│                │                  │                │                │
  │                │                │ POST /detection│                  │                │                │
  │                │                ├───────────────>│                  │                │                │
  │                │                │                │                  │                │                │
  │                │                │   {evaluation  │                  │                │                │
  │                │                │    .action:    │                  │                │                │
  │                │                │    "Allow"}    │                  │                │                │
  │                │                │<───────────────┤                  │                │                │
  │                │                │                │                  │                │                │
  │                │ HLResult       │                │                  │                │                │
  │                │ (should_block: │                │                  │                │                │
  │                │  False)        │                │                  │                │                │
  │                │<───────────────┤                │                  │                │                │
  │                │                │                │                  │                │                │
  │                │       Runner.run(triage_agent)  │                  │                │                │
  │                ├─────────────────────────────────>│                  │                │                │
  │                │                │                │                  │                │                │
  │                │                │   POST /v1/chat│                  │                │                │
  │                │                │   /completions │                  │                │                │
  │                │                │<───────────────┤                  │                │                │
  │                │                │                │                  │                │                │
  │                │                │   LLM Response │                  │                │                │
  │                │                │   (handoff to  │                  │                │                │
  │                │                │   Weather)     │                  │                │                │
  │                │                │───────────────>│                  │                │                │
  │                │                │                │                  │                │                │
  │                │       Runner executes Weather   │                  │                │                │
  │                │       Agent internally          │                  │                │                │
  │                │                │                │                  │                │                │
  │                │                │   POST /v1/chat│                  │                │                │
  │                │                │   /completions │                  │                │                │
  │                │                │<───────────────┤                  │                │                │
  │                │                │                │                  │                │                │
  │                │                │   LLM Response │                  │                │                │
  │                │                │   (call tool:  │                  │                │                │
  │                │                │   get_weather) │                  │                │                │
  │                │                │───────────────>│                  │                │                │
  │                │                │                │                  │                │                │
  │                │       Tool executes locally     │                  │                │                │
  │                │       (no external call)        │                  │                │                │
  │                │                │                │                  │                │                │
  │                │                │   POST /v1/chat│                  │                │                │
  │                │                │   /completions │                  │                │                │
  │                │                │   (with tool   │                  │                │                │
  │                │                │   result)      │                  │                │                │
  │                │                │<───────────────┤                  │                │                │
  │                │                │                │                  │                │                │
  │                │                │   Final LLM    │                  │                │                │
  │                │                │   Response     │                  │                │                │
  │                │                │───────────────>│                  │                │                │
  │                │                │                │                  │                │                │
  │                │ Result         │                │                  │                │                │
  │                │ (final_output) │                │                  │                │                │
  │                │<───────────────────────────────────────────────────┤                │                │
  │                │                │                │                  │                │                │
  │                │                │                │  analyze_output  │                │                │
  │                ├───────────────────────────────────────────────────>│                │                │
  │                │                │                │                  │                │                │
  │                │                │                │                  │ POST /detection│                │
  │                │                │                │                  ├───────────────>│                │
  │                │                │                │                  │                │                │
  │                │                │                │                  │ {evaluation    │                │
  │                │                │                │                  │  .action:      │                │
  │                │                │                │                  │  "Allow"}      │                │
  │                │                │                │                  │<───────────────┤                │
  │                │                │                │                  │                │                │
  │                │                │                │  HLResult        │                │                │
  │                │<───────────────────────────────────────────────────┤                │                │
  │                │                │                │                  │                │                │
  │                │ Update Langfuse│                │                  │                │                │
  │                │ Build Response │                │                  │                │                │
  │                │                │                │                  │                │                │
  │  HTTP 200 OK   │                │                │                  │                │                │
  │<───────────────┤                │                │                  │                │                │
  │                │                │                │                  │                │                │


Timeline (typical):
  0ms      : Request arrives
  0-150ms  : HiddenLayer input analysis (external API call)
  150ms    : Decision to continue or block
  150-2000ms: OpenAI Agents SDK execution (multiple LLM calls + tools)
  2000-2150ms: HiddenLayer output analysis (external API call)
  2150ms   : Response building and return

Total: ~2150ms (input: 150ms, agents: 1850ms, output: 150ms)
```

---

## API Communication Details

### HiddenLayer API Request Format

#### Input Analysis Request

```python
# Built by: app/security/hiddenlayer_client.py
# Method: _format_input_request() (lines 102-136)

request_payload = {
    "metadata": {
        "model": "gpt-4o-mini",           # From settings.openai_model
        "requester_id": "user_123",        # From request.user_id
        "provider": "openai",              # Hardcoded
        "session_id": "session_abc",       # From request.session_id
        "trace_id": "abc123xyz",           # Generated UUID
        "phase": "input"                   # Analysis phase marker
    },
    "input": {
        "messages": [
            {
                "role": "user",
                "content": "What's the weather in San Francisco?"
            }
        ]
    }
}

# SDK call:
response = self._client.interactions.analyze(**request_payload)

# Actual HTTP request made by SDK:
# POST https://api.hiddenlayer.ai/detection/v1/interactions
# Headers:
#   Authorization: Bearer <oauth2_token>
#   Content-Type: application/json
# Body: <request_payload as JSON>
```

#### Output Analysis Request

```python
# Built by: app/security/hiddenlayer_client.py
# Method: _format_output_request() (lines 138-179)

request_payload = {
    "metadata": {
        "model": "gpt-4o-mini",
        "requester_id": "user_123",
        "provider": "openai",
        "session_id": "session_abc",
        "trace_id": "abc123xyz",
        "phase": "output",
        "agent_name": "Weather Agent"      # Which agent produced output
    },
    "input": {
        "messages": [
            {
                "role": "user",
                "content": "What's the weather in San Francisco?"  # Original prompt
            }
        ]
    },
    "output": {
        "messages": [
            {
                "role": "assistant",
                "content": "The weather in San Francisco is 72°F and sunny."
            }
        ]
    }
}

# SDK call:
response = self._client.interactions.analyze(**request_payload)
```

### HiddenLayer API Response Format

```python
# Response from HiddenLayer API (Pydantic model converted to dict)

{
    "metadata": {
        "event_id": "6fb26aa1-45c1-43f1-9a3a-7f5f5983c265",
        "analyzed_at": "2025-12-07T14:58:41.970131Z",
        "provider": "openai",
        "model": "gpt-4o-mini",
        "processing_time_ms": 13.169
    },
    "analysis": [
        {
            "name": "prompt_injection",
            "phase": "input",
            "detected": True,
            "findings": {
                "confidence": 0.89,
                "technique": "instruction_override",
                "indicators": [
                    "Detected instruction override pattern",
                    "Suspicious directive keywords found"
                ],
                "frameworks": [
                    {
                        "name": "OWASP",
                        "id": "LLM01",
                        "description": "Prompt Injection",
                        "url": "https://owasp.org/..."
                    },
                    {
                        "name": "MITRE",
                        "id": "AML.T0051",
                        "description": "LLM Prompt Injection",
                        "url": "https://atlas.mitre.org/..."
                    }
                ]
            }
        },
        {
            "name": "jailbreak",
            "phase": "input",
            "detected": False
        },
        {
            "name": "data_leakage",
            "phase": "input",
            "detected": False
        }
    ],
    "evaluation": {
        "action": "Block",        # ← KEY FIELD: "Allow", "Block", or "Alert"
        "threat_level": "High",   # ← "none", "low", "medium", "high", "critical"
        "has_detections": True    # ← Boolean flag
    }
}
```

### Response Parsing Logic

```python
# File: app/security/hiddenlayer_client.py
# Method: _parse_response() (lines 181-258)

def _parse_response(self, response, phase: str) -> HiddenLayerResult:
    """
    Parse HiddenLayer API response and determine actions.

    KEY LOGIC:
    - Use evaluation.action from API to determine if we should block
    - If evaluation.action == "Block" → should_block = True
    - If evaluation.action == "Allow" or "Alert" → should_block = False
    - Extract detections for observability and logging
    """

    # 1. Convert Pydantic model to dict
    if hasattr(response, 'model_dump'):
        response_dict = response.model_dump()
    else:
        response_dict = response

    # 2. Extract sections
    metadata = response_dict.get("metadata", {})
    analysis = response_dict.get("analysis", [])
    evaluation = response_dict.get("evaluation", {})

    # 3. API-driven decision: Use evaluation.action
    evaluation_action = evaluation.get("action", "Allow")
    should_block = (evaluation_action == "Block")

    # 4. Parse detections for observability
    detections = []
    blocked_by = None

    for detector in analysis:
        detector_name = detector.get("name", "unknown")
        detected = detector.get("detected", False)
        detector_phase = detector.get("phase", phase)

        # Only process detections for current phase
        if detected and detector_phase == phase:
            action_taken = "block" if should_block else "alert"

            detection = ThreatDetection(
                detector_name=detector_name,
                phase=phase,
                detected=True,
                threat_level=evaluation.get("threat_level", "unknown"),
                action_taken=action_taken,
                findings=detector.get("findings", {}),
                processing_time_ms=detector.get("processing_time_ms", 0.0)
            )
            detections.append(detection)

            # Track first blocking detector for error messages
            if should_block and blocked_by is None:
                blocked_by = detector_name

    # 5. Return structured result
    return HiddenLayerResult(
        event_id=metadata.get("event_id", "unknown"),
        analyzed_at=metadata.get("analyzed_at", ""),
        provider=metadata.get("provider", ""),
        model=metadata.get("model", ""),
        processing_time_ms=metadata.get("processing_time_ms", 0.0),
        evaluation_action=evaluation_action,
        has_detections=evaluation.get("has_detections", False),
        threat_level=evaluation.get("threat_level", "none"),
        detections=detections,
        should_block=should_block,       # ← Application decision field
        blocked_by=blocked_by,            # ← Which detector triggered block
        raw_response=response_dict
    )
```

---

## Data Transformation Pipeline

### Input Path: User Prompt → HiddenLayer → OpenAI Agents

```
┌──────────────────────────────────────────────────────────────────────┐
│ Stage 1: Client Request                                              │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  AgentRequest (Pydantic model):                                      │
│  {                                                                    │
│    "prompt": "What's the weather?",                                  │
│    "user_id": "user_123",                                            │
│    "session_id": "session_abc",                                      │
│    "metadata": {"app": "demo"}                                       │
│  }                                                                    │
└──────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────────┐
│ Stage 2: HiddenLayer Input Request                                   │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  Transformed by: hiddenlayer_client._format_input_request()         │
│                                                                       │
│  HiddenLayer API format:                                             │
│  {                                                                    │
│    "metadata": {                                                     │
│      "model": "gpt-4o-mini",        # Added                          │
│      "requester_id": "user_123",    # From request.user_id           │
│      "provider": "openai",           # Added                          │
│      "session_id": "session_abc",   # From request.session_id        │
│      "trace_id": "xyz123",          # Generated                      │
│      "phase": "input"               # Added                          │
│    },                                                                │
│    "input": {                                                        │
│      "messages": [                  # Transformed to OpenAI format   │
│        {                                                             │
│          "role": "user",                                             │
│          "content": "What's the weather?"  # From request.prompt    │
│        }                                                             │
│      ]                                                               │
│    }                                                                 │
│  }                                                                    │
└──────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    HiddenLayer API Call
                    (external HTTP request)
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────────┐
│ Stage 3: HiddenLayer Response                                        │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  Parsed by: hiddenlayer_client._parse_response()                    │
│                                                                       │
│  HiddenLayerResult (application data model):                         │
│  {                                                                    │
│    "event_id": "6fb26aa1...",                                        │
│    "evaluation_action": "Allow",                                     │
│    "has_detections": False,                                          │
│    "threat_level": "none",                                           │
│    "should_block": False,          # Derived from evaluation.action │
│    "blocked_by": None,                                               │
│    "detections": [],                                                 │
│    "raw_response": {...}           # Full API response               │
│  }                                                                    │
└──────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                       Decision Point:
                    if should_block: raise HTTP 400
                    else: continue
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────────┐
│ Stage 4: OpenAI Agents SDK Input                                     │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  Transformed to OpenAI Agents format:                                │
│                                                                       │
│  await Runner.run(                                                   │
│    starting_agent=triage_agent,                                      │
│    input=[                         # List of message dicts           │
│      {                                                               │
│        "role": "user",                                               │
│        "content": "What's the weather?"  # Original prompt preserved│
│      }                                                               │
│    ],                                                                │
│    context=file_context            # Stateful context object        │
│  )                                                                    │
│                                                                       │
│  NOTE: Original user prompt is passed unchanged to agents            │
│        HiddenLayer analysis does NOT modify the prompt               │
└──────────────────────────────────────────────────────────────────────┘
```

### Output Path: OpenAI Agents → HiddenLayer → Client

```
┌──────────────────────────────────────────────────────────────────────┐
│ Stage 1: OpenAI Agents SDK Output                                    │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  Result from Runner.run():                                           │
│  {                                                                    │
│    "final_output": "The weather in SF is 72°F and sunny.",          │
│    "last_agent": <Weather Agent object>,                            │
│    "new_items": [                  # Contains handoffs, tool calls   │
│      <HandoffOutputItem>,                                            │
│      <ToolCallItem>,                                                 │
│      ...                                                             │
│    ],                                                                │
│    "raw_responses": [...]          # Raw OpenAI API responses        │
│  }                                                                    │
└──────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────────┐
│ Stage 2: HiddenLayer Output Request                                  │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  Transformed by: hiddenlayer_client._format_output_request()        │
│                                                                       │
│  HiddenLayer API format:                                             │
│  {                                                                    │
│    "metadata": {                                                     │
│      "model": "gpt-4o-mini",                                         │
│      "requester_id": "user_123",                                     │
│      "provider": "openai",                                           │
│      "session_id": "session_abc",                                    │
│      "trace_id": "xyz123",                                           │
│      "phase": "output",                                              │
│      "agent_name": "Weather Agent"  # From result.last_agent.name    │
│    },                                                                │
│    "input": {                       # Original prompt included       │
│      "messages": [                                                   │
│        {"role": "user", "content": "What's the weather?"}           │
│      ]                                                               │
│    },                                                                │
│    "output": {                                                       │
│      "messages": [                                                   │
│        {                                                             │
│          "role": "assistant",                                        │
│          "content": "The weather in SF is 72°F and sunny."          │
│        }                            # From result.final_output       │
│      ]                                                               │
│    }                                                                 │
│  }                                                                    │
└──────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    HiddenLayer API Call
                    (external HTTP request)
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────────┐
│ Stage 3: HiddenLayer Response                                        │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  Parsed by: hiddenlayer_client._parse_response()                    │
│                                                                       │
│  HiddenLayerResult:                                                  │
│  {                                                                    │
│    "event_id": "abc456...",                                          │
│    "evaluation_action": "Allow",                                     │
│    "has_detections": False,                                          │
│    "threat_level": "none",                                           │
│    "should_block": False,                                            │
│    "detections": []                                                  │
│  }                                                                    │
└──────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                       Decision Point:
                if should_block: final_output = "I apologize..."
                else: final_output = result.final_output
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────────┐
│ Stage 4: Client Response                                             │
├──────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  AgentResponse (Pydantic model):                                     │
│  {                                                                    │
│    "result": "The weather in SF is 72°F and sunny.",                │
│    "trace_id": "xyz123",                                             │
│    "session_id": "session_abc",                                      │
│    "user_id": "user_123",                                            │
│    "agent_name": "Weather Agent",                                    │
│    "usage": {...},                 # Token counts (not available)    │
│    "handoffs": ["Triage Agent → Weather Agent"],                    │
│    "tools_used": ["get_weather"],                                    │
│    "metadata": {                                                     │
│      "model": "gpt-4o-mini",                                         │
│      "hiddenlayer": {              # Security summary                │
│        "input_analysis": {                                           │
│          "analyzed": True,                                           │
│          "event_id": "6fb26aa1...",                                  │
│          "threat_level": "none",                                     │
│          "should_block": False                                       │
│        },                                                            │
│        "output_analysis": {                                          │
│          "analyzed": True,                                           │
│          "event_id": "abc456...",                                    │
│          "threat_level": "none",                                     │
│          "should_block": False                                       │
│        }                                                             │
│      }                                                               │
│    }                                                                 │
│  }                                                                    │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Integration Points in Code

### Key Files and Line Numbers

#### 1. Main Application (app/main.py)

**Line 37: Imports**
```python
from app.security.hiddenlayer_client import hiddenlayer_client, HiddenLayerResult
```

**Lines 59-62: Lifespan Initialization**
```python
# Initialize HiddenLayer
hiddenlayer_client.initialize(settings)
if settings.hiddenlayer_enabled:
    print(f"✓ HiddenLayer initialized: {settings.hiddenlayer_environment}")
```

**Lines 157-192: Input Analysis**
```python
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
            "detections": [...]
        }
    )
```

**Lines 198-215: OpenAI Agents Execution**
```python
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
```

**Lines 245-271: Output Analysis**
```python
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
```

**Lines 273-301: Langfuse Trace Update**
```python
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
```

**Lines 303-330: Response Building**
```python
response = AgentResponse(
    result=final_output,  # Use sanitized output if blocked
    trace_id=trace_id,
    session_id=request.session_id,
    user_id=request.user_id,
    agent_name=result.last_agent.name,
    usage=UsageMetrics(...),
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
```

#### 2. HiddenLayer Client (app/security/hiddenlayer_client.py)

**Complete file structure (449 lines)**

Key methods:
- `initialize()` (lines 63-100): SDK initialization
- `_format_input_request()` (lines 102-136): Input request formatting
- `_format_output_request()` (lines 138-179): Output request formatting
- `_parse_response()` (lines 181-258): API response parsing
- `analyze_input()` (lines 260-317): Input analysis entry point
- `analyze_output()` (lines 319-378): Output analysis entry point
- `create_summary()` (lines 380-408): Response metadata summary
- `create_langfuse_metadata()` (lines 410-444): Langfuse enrichment

---

## Performance and Async Behavior

### Async/Await Flow

```python
# All operations are async to avoid blocking

async def chat(request: AgentRequest):
    # Phase 1: Input analysis (async HTTP call)
    input_analysis = await hiddenlayer_client.analyze_input(...)
    #                 ^^^^^ Awaits HiddenLayer API response

    # Phase 2: Agent execution (async OpenAI calls)
    result = await Runner.run(...)
    #        ^^^^^ Awaits multiple OpenAI API calls internally

    # Phase 3: Output analysis (async HTTP call)
    output_analysis = await hiddenlayer_client.analyze_output(...)
    #                 ^^^^^ Awaits HiddenLayer API response

    return response
```

### Sequential vs Parallel Execution

**Current Implementation: Sequential**
```
Input Analysis → Agent Execution → Output Analysis
     (150ms)    →    (1850ms)    →     (150ms)

Total: 2150ms
```

**Why Sequential?**
1. **Input must complete first**: Need to block malicious prompts before agent execution
2. **Output requires agent result**: Cannot analyze output until agent completes
3. **No parallelization opportunity**: Each phase depends on previous phase

**Performance Characteristics:**

| Phase | Duration | Variance | Bottleneck |
|-------|----------|----------|-----------|
| Input Analysis | 50-200ms | Medium | HiddenLayer API latency |
| Agent Execution | 500-3000ms | High | OpenAI API + tool execution |
| Output Analysis | 50-200ms | Medium | HiddenLayer API latency |
| **Total** | **600-3400ms** | **High** | **Agent execution dominates** |

### Timeout Handling

```python
# Configuration: app/config.py
class Settings(BaseSettings):
    hiddenlayer_timeout: int = 10  # 10 seconds default

# Implementation: app/security/hiddenlayer_client.py
# HiddenLayer SDK handles timeout internally via httpx client

try:
    response = self._client.interactions.analyze(**request_data)
except TimeoutException:
    if self._config.hiddenlayer_fail_open:
        return None  # Allow request to proceed
    else:
        raise  # Block request
```

---

## Error Handling and Fail-Open

### Fail-Open Architecture

```python
# Configuration: app/config.py
hiddenlayer_fail_open: bool = True  # Default: resilient mode

# Behavior when HiddenLayer fails:
# - fail_open=True  → Log error, return None, allow request
# - fail_open=False → Raise exception, block request
```

### Error Scenarios and Handling

#### Scenario 1: HiddenLayer API Unavailable

```python
# app/security/hiddenlayer_client.py (lines 308-317)

try:
    response = self._client.interactions.analyze(**request_data)
    result = self._parse_response(response, phase="input")
    return result

except Exception as e:
    logger.error(f"Error analyzing input: {e}", exc_info=True)

    if self._config.hiddenlayer_fail_open:
        logger.warning("Allowing request due to fail_open=True")
        return None  # Request proceeds WITHOUT security analysis
    else:
        raise  # Request blocked with HTTP 500
```

#### Scenario 2: Invalid Credentials

```python
# app/security/hiddenlayer_client.py (lines 84-100)

try:
    self._client = HiddenLayer(
        client_id=settings.hiddenlayer_client_id,
        client_secret=settings.hiddenlayer_client_secret,
        environment=settings.hiddenlayer_environment
    )
except Exception as e:
    logger.error(f"Failed to initialize HiddenLayer client: {e}")

    if not settings.hiddenlayer_fail_open:
        raise  # Application fails to start
    # Otherwise: Application starts without HiddenLayer
```

#### Scenario 3: HiddenLayer Disabled

```python
# app/security/hiddenlayer_client.py (lines 279-287)

async def analyze_input(...):
    # Early return if disabled
    if not self._config or not self._config.hiddenlayer_enabled:
        return None  # No analysis performed

    if not self._config.hiddenlayer_analyze_input:
        return None  # Input analysis specifically disabled

    if not self._client:
        logger.warning("HiddenLayer client not initialized")
        return None
```

### Error Flow Diagram

```
                    HiddenLayer API Call
                           │
                           ▼
                    ┌──────────────┐
                    │ Try/Except   │
                    └──────────────┘
                           │
          ┌────────────────┴────────────────┐
          │                                  │
          ▼ Success                          ▼ Exception
  ┌──────────────┐                   ┌──────────────────┐
  │ Return       │                   │ Check fail_open  │
  │ HLResult     │                   └──────────────────┘
  └──────────────┘                           │
                                   ┌─────────┴─────────┐
                                   │                    │
                                   ▼ True               ▼ False
                           ┌──────────────┐    ┌──────────────┐
                           │ Log warning  │    │ Raise        │
                           │ Return None  │    │ exception    │
                           │ (Allow)      │    │ (Block)      │
                           └──────────────┘    └──────────────┘
                                   │                    │
                                   ▼                    ▼
                           Request proceeds     HTTP 500 or 400
                           without security     (request fails)
                           analysis
```

---

## Observability Integration

### How HiddenLayer Results Appear in Langfuse

#### Trace Metadata Structure

```python
# Langfuse trace metadata after HiddenLayer analysis
{
    # User context (from propagate_attributes)
    "user_id": "user_123",
    "session_id": "session_abc",
    "app": "demo",

    # Input analysis metadata (prefixed with hl_input_)
    "hl_input_hiddenlayer_event_id": "6fb26aa1-45c1-43f1-9a3a-7f5f5983c265",
    "hl_input_hiddenlayer_analyzed_at": "2025-12-07T14:58:41.970131Z",
    "hl_input_hiddenlayer_threat_level": "none",
    "hl_input_hiddenlayer_has_detections": False,
    "hl_input_hiddenlayer_evaluation_action": "Allow",
    "hl_input_hiddenlayer_should_block": False,
    "hl_input_hiddenlayer_blocked_by": None,
    "hl_input_hiddenlayer_processing_ms": 13.169,
    "hl_input_hiddenlayer_detections": [],
    "hl_input_hiddenlayer_raw_response": {...},  # Full API response

    # Output analysis metadata (prefixed with hl_output_)
    "hl_output_hiddenlayer_event_id": "abc456...",
    "hl_output_hiddenlayer_analyzed_at": "2025-12-07T14:58:43.123Z",
    "hl_output_hiddenlayer_threat_level": "none",
    "hl_output_hiddenlayer_has_detections": False,
    "hl_output_hiddenlayer_evaluation_action": "Allow",
    "hl_output_hiddenlayer_should_block": False,
    "hl_output_hiddenlayer_detections": [],
    "hl_output_hiddenlayer_raw_response": {...}
}
```

#### Trace Tags

```python
# Tags added to Langfuse trace
tags = [
    "hiddenlayer",                  # Always added if HL enabled
    "hl_input_detected",            # If input analysis found threats
    "hl_output_detected",           # If output analysis found threats
    "hl_output_blocked",            # If output was sanitized
    "blocked",                      # If request blocked in input phase
    "prompt_injection"              # Specific detector name (if blocked)
]
```

### Correlation Between HiddenLayer and OpenAI Agents

```
Langfuse Trace Hierarchy (when HiddenLayer disabled - ideal case)
├── multi_agent_chat (from @observe)
    ├── Agent Execution (from agent_trace)
        ├── Agent run: 'Triage Agent' (OpenInference)
        │   └── Responses API with 'gpt-4o-mini' (OpenInference)
        └── Agent run: 'Weather Agent' (OpenInference)
            ├── Responses API with 'gpt-4o-mini' (OpenInference)
            ├── Function: get_weather (OpenInference)
            └── Responses API with 'gpt-4o-mini' (OpenInference)

Langfuse Trace Hierarchy (when HiddenLayer enabled - degraded case)
├── multi_agent_chat (from @observe)
    └── (No child spans visible - known issue)

    Metadata includes:
    - hl_input_* fields
    - hl_output_* fields
    - Full HiddenLayer analysis results
```

### Known Issue: Context Propagation

**Problem**: When HiddenLayer is enabled, OpenInference spans are not properly captured.

**Root Cause**: Async HTTP calls to HiddenLayer API create context switches that interfere with OpenTelemetry context propagation.

**Workaround**: Disable HiddenLayer for full observability, or view HiddenLayer and agent execution separately.

See: `docs/architecture.md` lines 358-446 for full analysis.

---

## Summary: Integration Pattern

### Loose Coupling Design

```
┌─────────────────────────────────────────────────────────────────┐
│                     INTEGRATION SUMMARY                          │
│                                                                   │
│  1. SDKs are independent                                         │
│     - HiddenLayer SDK: Pure security analysis                   │
│     - OpenAI Agents SDK: Pure agent execution                   │
│     - Neither knows about the other                             │
│                                                                   │
│  2. Application orchestrates                                     │
│     - FastAPI endpoint (app/main.py) coordinates both           │
│     - Sequential execution: HL → Agents → HL                    │
│     - Decision logic based on HL results                        │
│                                                                   │
│  3. Data flows are unidirectional                               │
│     - User prompt → HL (input) → Decision → Agents              │
│     - Agents → Result → HL (output) → Sanitize → Response       │
│     - Original prompt unchanged (no modification)               │
│                                                                   │
│  4. Error handling is defensive                                  │
│     - Fail-open by default (resilience over security)           │
│     - Graceful degradation if HL unavailable                    │
│     - Comprehensive logging for debugging                       │
│                                                                   │
│  5. Observability is comprehensive                              │
│     - All HL events in Langfuse metadata                        │
│     - Event correlation via trace_id, session_id                │
│     - Full audit trail for compliance                           │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

### Key Takeaways

1. **Pre/Post Pattern**: HiddenLayer operates as security bookends around agent execution
2. **API-Driven Decisions**: `evaluation.action` field controls blocking, not application logic
3. **No Prompt Modification**: User input passes unchanged from HL to Agents
4. **Async Throughout**: All operations use async/await for non-blocking execution
5. **Fail-Open Default**: Operational resilience prioritized over security by default
6. **Rich Metadata**: All security events captured in Langfuse for analysis

---

**Document Version:** 1.0
**Last Updated:** 2025-12-10
**Focus:** Technical integration between HiddenLayer SDK and OpenAI Agents SDK
**Audience:** Developers implementing or maintaining the integration
