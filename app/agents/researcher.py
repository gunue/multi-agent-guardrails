"""Research assistant specialist agent."""

from agents import Agent
from app.tools.web_search import create_web_search_tool


researcher_agent = Agent(
    name="Research Assistant",
    handoff_description="Specialist for web search and research tasks",
    instructions="""You are a research specialist.

Your responsibilities:
- Use the web search tool to find current information, news, and general knowledge
- Synthesize information from search results effectively
- Provide well-structured summaries of your findings
- Cite sources when presenting information
- Differentiate between facts and opinions in search results
- Handle queries about current events, recent developments, and general information

After providing research results, you can hand back to the triage agent if needed.""",
    tools=[create_web_search_tool()]
)
