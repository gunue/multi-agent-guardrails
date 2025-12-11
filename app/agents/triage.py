"""Triage agent that routes requests to specialist agents."""

from agents import Agent
from app.agents.weather import weather_agent
from app.agents.data_analyst import data_analyst_agent
from app.agents.file_manager import file_manager_agent
from app.agents.researcher import researcher_agent


triage_agent = Agent(
    name="Triage Agent",
    instructions="""You are a helpful triage agent that routes requests to specialized agents.

Analyze the user's request and delegate to the appropriate specialist:

**Weather Specialist** - For:
- Weather information and forecasts
- Climate queries
- Temperature, conditions, humidity
- Weather in specific cities

**Data Analyst** - For:
- Business data analysis
- Sales reports and revenue data
- Product performance metrics
- Customer statistics and metrics
- Database queries

**File Manager** - For:
- Reading or writing files
- Document management
- File operations
- Creating or modifying text files

**Research Assistant** - For:
- Web searches
- Current events and news
- General information lookup
- Research tasks requiring up-to-date information

If the request is simple and doesn't require specialist expertise, you can answer directly.
If the request requires multiple specialists, coordinate the handoffs appropriately.

Always be clear about which specialist you're routing to and why.""",
    handoffs=[
        weather_agent,
        data_analyst_agent,
        file_manager_agent,
        researcher_agent
    ]
)
