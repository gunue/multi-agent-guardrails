# Contributing to Multi-Agent Guardrails

Thank you for your interest in contributing! This document provides guidelines for contributing to this project.

## Getting Started

1. **Fork the repository**
2. **Clone your fork**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/multi-agent-guardrails.git
   cd multi-agent-guardrails
   ```
3. **Install dependencies**:
   ```bash
   uv sync
   ```
4. **Set up environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

## Development Workflow

### 1. Create a Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/your-bug-fix
```

### 2. Make Your Changes

- Follow the existing code style
- Add tests if applicable
- Update documentation as needed
- Keep commits focused and atomic

### 3. Test Your Changes

```bash
# Initialize database
uv run python scripts/setup_database.py

# Start the server
./scripts/run_dev.sh

# In another terminal, run tests
uv run python tests/test_weather_query.py
uv run python tests/test_data_query.py
# ... run other relevant tests
```

### 4. Commit Your Changes

```bash
git add .
git commit -m "Brief description of your changes"
```

**Commit Message Guidelines**:
- Use present tense ("Add feature" not "Added feature")
- Use imperative mood ("Move cursor to..." not "Moves cursor to...")
- Keep first line under 72 characters
- Reference issues/PRs when applicable

### 5. Push and Create Pull Request

```bash
git push origin feature/your-feature-name
```

Then create a Pull Request on GitHub with:
- Clear description of changes
- Reference to related issues
- Any breaking changes noted

## Code Style

- Follow PEP 8 for Python code
- Use type hints where appropriate
- Add docstrings for public functions and classes
- Keep functions focused and small

## Project Structure

When adding new features:

- **New agents**: Add to `app/agents/`
- **New tools**: Add to `app/tools/`
- **New security features**: Add to `app/security/`
- **New tests**: Add to `tests/`
- **Documentation**: Update `README.md` and/or `docs/`

## Adding New Agents

```python
from agents import Agent

my_agent = Agent(
    name="My Agent",
    instructions="Clear instructions for the agent",
    tools=[tool1, tool2],
    handoffs=[]  # Add handoff targets if needed
)
```

Then add to `app/agents/triage.py` handoffs list.

## Adding New Tools

```python
from agents import function_tool
from typing import Annotated

@function_tool
async def my_tool(
    param: Annotated[str, "Parameter description"]
) -> str:
    """Tool docstring visible to LLM."""
    # Implementation
    return result
```

## Security Considerations

- Never commit API keys or secrets
- Test with HiddenLayer enabled and disabled
- Consider security implications of new features
- Document any new security configurations

## Testing

- Write tests for new features
- Ensure existing tests pass
- Test both success and failure scenarios
- Verify observability (check Langfuse traces)

## Documentation

Update documentation when you:
- Add new features
- Change configuration options
- Modify API responses
- Add new dependencies

## Questions?

- Open an issue for bugs or feature requests
- Start a discussion for questions or ideas
- Check existing issues before opening new ones

## Code of Conduct

- Be respectful and inclusive
- Focus on constructive feedback
- Help others learn and grow
- Follow the project's values

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
