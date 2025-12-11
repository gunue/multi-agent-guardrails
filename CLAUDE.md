# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Multi-agent system built with FastAPI and OpenAI Agents SDK, featuring comprehensive observability through Langfuse. Implements a triage-specialist pattern where a triage agent routes user requests to specialized agents (Weather, Data Analyst, File Manager, Research Assistant).

## Essential Commands

### Development
```bash
# Start development server
./scripts/run_dev.sh
# Or manually:
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Initialize/reset database
uv run python scripts/setup_database.py

# Install dependencies (if needed)
uv sync
```

### Testing
```bash
# Run individual test scripts
uv run python tests/test_weather_query.py
uv run python tests/test_data_query.py
uv run python tests/test_file_ops.py
uv run python tests/test_research.py
uv run python tests/test_multi_handoff.py
uv run python tests/test_concurrent.py
```

## Architecture

### Multi-Agent System
The application uses a **triage-specialist pattern**:

1. **Triage Agent** (`app/agents/triage.py`) - Entry point that analyzes requests and delegates via handoffs
2. **Specialist Agents** - Weather, Data Analyst, File Manager, Research Assistant
3. **Agent Handoffs** - Configured via `handoffs` list on the triage agent

Agent execution flow:
- Request enters via `/chat` endpoint
- Triage agent analyzes and hands off to specialist
- Specialist executes using assigned tools
- Result returns with handoff tracking

### Dual Observability System

The application uses **two complementary observability approaches**:

1. **OpenInference Instrumentation** (`app/observability.py:init_openinference`)
   - Auto-instruments OpenAI Agents SDK via `OpenAIAgentsInstrumentor().instrument()`
   - Captures LLM calls, tool invocations, agent executions automatically
   - Sends OTLP spans to Langfuse endpoint: `{LANGFUSE_URL}/api/public/ingestion/otel`
   - Configured in `opentelemetry.sdk.trace.TracerProvider` with `SimpleSpanProcessor`

2. **Langfuse @observe() Decorators** (`app/main.py:chat`)
   - Explicit tracing on API endpoints with `@observe(name="multi_agent_chat")`
   - Uses `propagate_attributes()` context manager to add user_id, session_id, metadata to all child spans
   - Enables future integration with Langfuse input control features

**Key Pattern**: Use SDK's `agent_trace()` context manager with `group_id=session_id` to group conversation turns:
```python
with propagate_attributes(user_id=..., session_id=..., metadata=...):
    with agent_trace("Agent Execution", group_id=request.session_id):
        result = await Runner.run(...)
```

### Context-Aware Tools

Tools can maintain state across executions using `RunContextWrapper[T]`:

```python
@function_tool
async def read_file(
    context: RunContextWrapper[FileContext],
    filename: Annotated[str, "Description"]
) -> str:
    # Access/modify context
    context.context.last_file_read = filename
    context.context.files_accessed.append(filename)
```

The `FileContext` class (defined in `app/tools/file_operations.py`) tracks file operations across the conversation.

## Key Implementation Patterns

### Adding New Agents
1. Create agent file in `app/agents/`
2. Import tools from `app/tools/`
3. Define agent using `Agent(name=..., instructions=..., tools=[...], handoffs=[...])`
4. Add to triage agent's `handoffs` list in `app/agents/triage.py`

### Adding New Tools
Use the `@function_tool` decorator from `agents` package:

```python
from agents import function_tool
from typing import Annotated

@function_tool
def tool_name(
    param: Annotated[str, "Parameter description"]
) -> str:
    """Tool docstring - visible to LLM"""
    return result
```

For async tools with context:
```python
@function_tool
async def tool_name(
    context: RunContextWrapper[YourContextType],
    param: Annotated[str, "Description"]
) -> str:
    # Access context.context to read/modify state
    return result
```

### Response Extraction
Agent results contain structured information in `result.new_items`:
- `HandoffOutputItem` - Agent-to-agent transitions (has `source_agent`, `target_agent`)
- `ToolCallItem` - Tool invocations (access tool name via `raw_item.name` or `raw_item.function.name`)

See `app/main.py:chat` lines 140-162 for extraction pattern.

## Configuration

All configuration via `.env` file and `app/config.py`:
- `OPENAI_API_KEY` - Required for agent execution
- `OPENAI_MODEL` - Defaults to `gpt-4o-mini`
- `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_URL` - Required for observability
- `DATABASE_URL` - SQLite database path (defaults to `sqlite+aiosqlite:///data/sample_data.db`)
- `FILES_BASE_PATH` - File operations directory (defaults to `data/files`)

Settings loaded via `pydantic-settings` from environment with `@lru_cache()` for performance.

## Database

SQLite database at `data/sample_data.db` with three tables:
- `sales` - Daily revenue records (date, total_revenue, period)
- `products` - Product performance (product_name, units_sold, revenue)
- `customer_metrics` - KPIs (metric, value, period)

Must initialize before first use: `uv run python scripts/setup_database.py`

## Testing Strategy

Tests are scripts that make HTTP requests to running server:
- Each test demonstrates specific agent/tool capability
- Tests verify observability by checking response metadata (handoffs, tools_used, etc.)
- `test_concurrent.py` validates trace isolation between concurrent requests
- Run server first, then execute test scripts

## Important Notes

- Agent SDK currently doesn't expose token usage metrics in responses (see `app/main.py:172-176`)
- File operations are relative to `FILES_BASE_PATH`, not absolute paths
- Weather tool is mock implementation - returns simulated data
- Langfuse client must flush on shutdown to ensure trace delivery
- Use `propagate_attributes()` to ensure user_id/session_id appear on all spans
