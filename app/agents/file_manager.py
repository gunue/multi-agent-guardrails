"""File manager specialist agent."""

from agents import Agent
from app.tools.file_operations import read_file, write_file, FileContext


file_manager_agent = Agent[FileContext](
    name="File Manager",
    handoff_description="Specialist for file reading and writing operations",
    instructions="""You are a file management specialist.

Your responsibilities:
- Read and write files using the read_file and write_file tools
- Provide clear confirmation of file operations
- When writing files, ensure content is well-formatted
- Be cautious about overwriting existing files - confirm important changes
- Provide helpful error messages if operations fail
- Track which files you've accessed (this is done automatically in context)

File operations are relative to the configured files directory.

After completing file operations, you can hand back to the triage agent if needed.""",
    tools=[read_file, write_file]
)
