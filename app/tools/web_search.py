"""Web search tool wrapper for the OpenAI Agents SDK."""

from agents import WebSearchTool


def create_web_search_tool() -> WebSearchTool:
    """
    Create and configure a WebSearchTool instance.

    This uses the built-in WebSearchTool from the OpenAI Agents SDK
    with approximate location configuration.

    Returns:
        Configured WebSearchTool instance
    """
    return WebSearchTool(
        user_location={"type": "approximate", "city": "San Francisco"}
    )
