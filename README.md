# Multi-Agent System with Security Guardrails and Observability

Multi-agent system built with FastAPI and OpenAI Agents SDK, featuring **HiddenLayer security guardrails** for threat detection and **comprehensive Langfuse observability** for detailed monitoring of agent interactions, tool usage, and LLM calls.

## Overview

This application implements a **triage-specialist pattern** where a triage agent routes user requests to specialized agents based on the request type. It demonstrates:

- **Security Guardrails** with HiddenLayer for input/output threat detection and blocking
- **Multi-agent orchestration** with handoffs between specialists
- **Comprehensive observability** using Langfuse and OpenInference
- **4 types of tools**: Simple functions, async database queries, context-aware file operations, and web search
- **Full traceability** of conversations, agent handoffs, tool calls, security events, and token usage
- **Three-phase flow**: Input Analysis → Agent Execution → Output Analysis

## Architecture

### Security Layer (HiddenLayer Guardrails)

The application implements a **three-phase security flow** to protect against threats:

1. **Input Analysis (Pre-Agent)**
   - Analyzes user prompts before agent execution
   - Detects prompt injection, jailbreaks, PII, malicious code, etc.
   - Blocks requests if threats detected (configurable)
   - Returns detailed threat information to user

2. **Agent Execution (Protected)**
   - Agents execute only if input passes security checks
   - Full observability of agent operations
   - Context-aware tool execution

3. **Output Analysis (Post-Agent)**
   - Analyzes agent responses before returning to user
   - Detects inappropriate content, data leakage, harmful advice, etc.
   - Sanitizes or blocks output if threats detected
   - Returns safe fallback message when needed

**Security Features:**
- Real-time threat detection via HiddenLayer Interactions API
- Configurable fail-open/fail-closed policies
- Input and output analysis can be enabled/disabled independently
- Detailed threat metadata captured in Langfuse traces
- Support for multiple detector types (see HiddenLayer documentation)

### Agent System

1. **Triage Agent** - Routes requests to appropriate specialists
   - Analyzes user requests
   - Delegates to specialized agents via handoffs
   - Coordinates multi-agent workflows

2. **Weather Specialist** - Handles weather queries
   - Uses `get_current_weather` tool
   - Provides weather information and forecasts

3. **Data Analyst** - Processes business data queries
   - Uses async `query_sales_data` tool
   - Queries SQLite database for revenue, products, and customer metrics

4. **File Manager** - Manages file operations
   - Uses context-aware `read_file` and `write_file` tools
   - Tracks file access history in context

5. **Research Assistant** - Performs web searches
   - Uses built-in `WebSearchTool` from OpenAI Agents SDK
   - Finds current information and news

### Observability Stack

**Dual Observability Approach:**

1. **OpenInference Instrumentation**
   - Automatic tracing of OpenAI SDK calls
   - Captures LLM requests, responses, and tool invocations
   - Sends OTLP spans to Langfuse

2. **Langfuse @observe() Decorators**
   - Additional custom tracing on API endpoints
   - Enriches traces with user_id, session_id, and metadata
   - Enables future input control integration

**What's Captured:**
- Complete conversation flows with session grouping
- Agent handoffs between specialists
- Tool usage with arguments and results
- LLM calls with prompts and responses
- Token usage and cost tracking
- User attribution (user_id, session_id)
- Custom metadata for business context
- Error tracking with full context
- **HiddenLayer security events**:
  - Threat detection results for input and output
  - Detector names and findings
  - Threat levels and actions taken
  - Event IDs for correlation with HiddenLayer UI
  - Blocking decisions and reasons

## Project Structure

```
.
├── .env                    # Environment configuration
├── .env.example            # Environment template
├── pyproject.toml          # uv project dependencies
├── README.md               # This file
├── CLAUDE.md               # Project instructions for Claude Code
├── app/
│   ├── main.py            # FastAPI application with security integration
│   ├── config.py          # Configuration management
│   ├── observability.py   # Langfuse & OpenInference setup
│   ├── agents/            # Agent definitions
│   │   ├── triage.py      # Triage agent
│   │   ├── weather.py     # Weather specialist
│   │   ├── data_analyst.py # Data analyst
│   │   ├── file_manager.py # File manager
│   │   └── researcher.py  # Research assistant
│   ├── tools/             # Tool implementations
│   │   ├── weather_api.py # Weather tool
│   │   ├── database.py    # Database query tool
│   │   ├── file_operations.py # File tools
│   │   └── web_search.py  # Web search wrapper
│   ├── security/          # Security guardrails
│   │   └── hiddenlayer_client.py # HiddenLayer integration
│   └── models/            # API models
│       ├── request.py     # Request models
│       └── response.py    # Response models
├── tests/                 # Test scripts
│   ├── test_weather_query.py
│   ├── test_data_query.py
│   ├── test_file_ops.py
│   ├── test_research.py
│   ├── test_multi_handoff.py
│   └── test_concurrent.py
├── data/
│   ├── sample_data.db     # SQLite database
│   └── files/             # File operations directory
└── scripts/
    ├── setup_database.py  # Database initialization
    └── run_dev.sh         # Development server
```

## Setup

### Prerequisites

- Python 3.13+ (3.10+ may work but 3.13 recommended)
- [uv](https://github.com/astral-sh/uv) package manager
- OpenAI API key
- Langfuse instance (cloud or self-hosted)
- HiddenLayer account with API credentials (optional but recommended)

### Installation

1. **Clone or navigate to the project directory**

```bash
cd multi-agent-guardrails
```

2. **Configure environment variables**

Copy `.env.example` to `.env` and configure:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here

# Langfuse Configuration
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_URL=https://cloud.langfuse.com  # or your self-hosted URL
LANGFUSE_OTLP_ENABLED=true

# HiddenLayer Configuration (optional)
HIDDENLAYER_ENABLED=true
HIDDENLAYER_CLIENT_ID=your_client_id_here
HIDDENLAYER_CLIENT_SECRET=your_client_secret_here
HIDDENLAYER_ENVIRONMENT=prod-eu  # or prod-us
HIDDENLAYER_ANALYZE_INPUT=true
HIDDENLAYER_ANALYZE_OUTPUT=true
HIDDENLAYER_FAIL_OPEN=true  # Allow requests if HiddenLayer fails
HIDDENLAYER_TIMEOUT=10
```

**HiddenLayer Configuration Notes:**
- Set `HIDDENLAYER_ENABLED=false` to disable security guardrails
- `HIDDENLAYER_FAIL_OPEN=true`: Allow requests if HiddenLayer API is unavailable
- `HIDDENLAYER_FAIL_OPEN=false`: Block requests if HiddenLayer API is unavailable
- Input and output analysis can be toggled independently

3. **Dependencies are already installed**

The project uses `uv` and dependencies are already installed. If you need to reinstall:

```bash
uv sync
```

4. **Initialize the database**

```bash
uv run python scripts/setup_database.py
```

### Running the Application

#### Start the server:

```bash
./scripts/run_dev.sh
```

Or manually:

```bash
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The server will be available at:
- **API**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## Usage

### API Endpoint

**POST /chat**

Send requests to the multi-agent system:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "What'\''s the weather in Tokyo?",
    "user_id": "user_123",
    "session_id": "session_456",
    "metadata": {"source": "api_test"}
  }'
```

**Request Fields:**
- `prompt` (string, required): User's input prompt
- `user_id` (string, required): Unique user identifier
- `session_id` (string, required): Session identifier for grouping
- `metadata` (object, optional): Additional metadata

**Response Fields:**
- `result`: Agent's response (sanitized if output was blocked)
- `trace_id`: Trace identifier
- `session_id`: Session identifier
- `user_id`: User identifier
- `agent_name`: Final agent that handled the request
- `usage`: Token usage metrics
- `handoffs`: List of agent handoffs
- `tools_used`: List of tools invoked
- `metadata`: Additional context including:
  - `context_files_accessed`: Files accessed during execution
  - `hiddenlayer`: Security analysis results
    - `input_analysis`: Input threat detection summary
    - `output_analysis`: Output threat detection summary

**Error Responses:**

If input is blocked by security policy, returns HTTP 400:
```json
{
  "error": "Request blocked by security policy",
  "reason": "Detected threat: prompt_injection",
  "threat_level": "high",
  "event_id": "evt_...",
  "detections": [...]
}
```

### Running Tests

The project includes 6 comprehensive test scripts:

```bash
# Test individual agents
uv run python tests/test_weather_query.py
uv run python tests/test_data_query.py
uv run python tests/test_file_ops.py
uv run python tests/test_research.py

# Test complex scenarios
uv run python tests/test_multi_handoff.py  # Multiple handoffs
uv run python tests/test_concurrent.py      # Concurrent requests
```

Each test demonstrates different aspects:
- **test_weather_query.py**: Simple tool usage, agent handoffs
- **test_data_query.py**: Async database queries
- **test_file_ops.py**: Context-aware file operations
- **test_research.py**: Web search integration
- **test_multi_handoff.py**: Complex multi-agent coordination
- **test_concurrent.py**: Observability isolation with concurrent requests

**Note**: Tests will run with HiddenLayer security if configured. To test without security, set `HIDDENLAYER_ENABLED=false` in your `.env` file.

## Observability

### Viewing Traces and Security Events in Langfuse

1. **Open Langfuse UI**: (your configured LANGFUSE_URL)

2. **Navigate to Traces**:
   - View all traces from the multi-agent system
   - Filter by `user_id`, `session_id`, or metadata
   - See complete conversation flows

3. **Inspect Trace Details**:
   - **Root Trace**: "multi_agent_chat" with user/session info
   - **Child Spans**:
     - Agent execution spans
     - LLM generation spans
     - Tool call spans
     - Handoff events
   - **Metrics**: Token usage, latency, costs

4. **Session Grouping**:
   - Navigate to **Sessions** tab
   - Group by `session_id` to see conversation history
   - View cumulative token usage per session

5. **User Analytics**:
   - Navigate to **Users** tab
   - Track activity per `user_id`
   - Cross-session metrics

### What to Look For

- ✓ **Trace Structure**: Root → Agent → LLM → Tools
- ✓ **User Attribution**: user_id and session_id captured
- ✓ **Handoff Tracking**: Source → Target agent transitions
- ✓ **Tool Invocations**: Arguments, results, execution time
- ✓ **Token Metrics**: Input, output, total tokens
- ✓ **Context Preservation**: File access history maintained
- ✓ **Error Tracking**: Full error context when failures occur
- ✓ **Concurrent Isolation**: Separate traces for concurrent requests
- ✓ **Security Events**: HiddenLayer threat detection results
  - Input/output analysis results in metadata
  - Threat levels and detector findings
  - Blocking decisions and reasons
  - Event IDs for correlation with HiddenLayer UI
  - Tags: `hiddenlayer`, `hl_input_detected`, `hl_output_detected`, `hl_output_blocked`

## Security Features Deep Dive

### HiddenLayer Integration

The application integrates with HiddenLayer's Interactions API to provide real-time threat detection:

**Threat Detection Capabilities:**
- Prompt injection attacks
- Jailbreak attempts
- PII leakage (input and output)
- Malicious code generation
- Inappropriate content
- Data exfiltration attempts
- And more (see HiddenLayer documentation)

**Implementation Details:**

The security layer is implemented in `app/security/hiddenlayer_client.py`:
- Singleton pattern for client management
- Async analysis for non-blocking operation
- Structured result parsing with `HiddenLayerResult` dataclass
- Comprehensive error handling with fail-open/fail-closed modes
- Integration with Langfuse for security event tracing

**Configuration Options:**

```python
# Enable/disable entire system
HIDDENLAYER_ENABLED=true

# Analyze user inputs before agent execution
HIDDENLAYER_ANALYZE_INPUT=true

# Analyze agent outputs before returning to user
HIDDENLAYER_ANALYZE_OUTPUT=true

# Behavior when HiddenLayer API is unavailable
HIDDENLAYER_FAIL_OPEN=true  # Continue without analysis
# or
HIDDENLAYER_FAIL_OPEN=false  # Block all requests

# API timeout in seconds
HIDDENLAYER_TIMEOUT=10

# Environment (region)
HIDDENLAYER_ENVIRONMENT=prod-eu  # or prod-us
```

### Viewing Security Events

**In Langfuse:**
1. Open trace in Langfuse UI
2. Check trace metadata for `hiddenlayer_*` fields
3. Look for tags: `hiddenlayer`, `blocked`, `hl_input_detected`, etc.
4. View detailed detector findings and threat levels

**In HiddenLayer UI:**
1. Use `event_id` from response to find event in HiddenLayer
2. View detailed analysis and detector breakdowns
3. Correlate with Langfuse traces for complete picture

## Support

For issues or questions:
- Langfuse documentation: https://langfuse.com/docs
- OpenAI Agents SDK: https://github.com/openai/openai-agents-python
- HiddenLayer documentation: https://docs.hiddenlayer.com
- FastAPI documentation: https://fastapi.tiangolo.com

## Dependencies

Key dependencies (see `pyproject.toml` for complete list):
- `fastapi>=0.123.9` - Web framework
- `openai-agents>=0.6.2` - Multi-agent orchestration
- `langfuse>=3.10.5` - Observability and tracing
- `hiddenlayer-sdk>=3.2.0` - Security guardrails
- `openinference-instrumentation-openai-agents>=1.4.0` - Auto-instrumentation
- `aiosqlite>=0.21.0` - Async database queries

## Summary

This project demonstrates a **production-ready multi-agent system** with:

1. **Security First**: HiddenLayer guardrails protect against prompt injection, jailbreaks, PII leakage, and other threats
2. **Full Observability**: Langfuse captures every agent handoff, tool call, LLM interaction, and security event
3. **Flexible Architecture**: Easy to add new agents, tools, and security policies
4. **Context Awareness**: Tools can maintain state across agent executions
5. **Enterprise Ready**: Configurable fail-open/fail-closed policies, comprehensive error handling, and full traceability

The three-phase flow (Input Analysis → Agent Execution → Output Analysis) ensures that both user inputs and agent outputs are protected, while comprehensive observability provides visibility into every step of the process.
