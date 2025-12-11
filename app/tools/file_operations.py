"""File operations tools with context tracking."""

from agents import function_tool, RunContextWrapper
from typing import Annotated
from pydantic import BaseModel
import aiofiles
import os
from app.config import get_settings


class FileContext(BaseModel):
    """Context for tracking file operations."""
    last_file_read: str | None = None
    last_file_written: str | None = None
    files_accessed: list[str] = []


@function_tool
async def read_file(
    context: RunContextWrapper[FileContext],
    filename: Annotated[str, "Name of file to read (relative to files directory)"]
) -> str:
    """
    Read contents of a file.

    This tool reads a file from the configured files directory
    and tracks the operation in context.

    Args:
        context: Run context wrapper for state management
        filename: Name of the file to read

    Returns:
        File contents as a string
    """
    settings = get_settings()
    filepath = os.path.join(settings.files_base_path, filename)

    if not os.path.exists(filepath):
        return f"Error: File '{filename}' not found in {settings.files_base_path}"

    try:
        async with aiofiles.open(filepath, 'r') as f:
            content = await f.read()

        # Update context
        context.context.last_file_read = filename
        if filename not in context.context.files_accessed:
            context.context.files_accessed.append(filename)

        return content

    except Exception as e:
        return f"Error reading file '{filename}': {str(e)}"


@function_tool
async def write_file(
    context: RunContextWrapper[FileContext],
    filename: Annotated[str, "Name of file to write (relative to files directory)"],
    content: Annotated[str, "Content to write to the file"]
) -> str:
    """
    Write content to a file.

    This tool writes content to a file in the configured files directory
    and tracks the operation in context.

    Args:
        context: Run context wrapper for state management
        filename: Name of the file to write
        content: Content to write

    Returns:
        Success message with file details
    """
    settings = get_settings()
    filepath = os.path.join(settings.files_base_path, filename)

    # Ensure directory exists
    os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else settings.files_base_path, exist_ok=True)

    try:
        async with aiofiles.open(filepath, 'w') as f:
            await f.write(content)

        # Update context
        context.context.last_file_written = filename
        if filename not in context.context.files_accessed:
            context.context.files_accessed.append(filename)

        return f"Successfully wrote {len(content)} characters to '{filename}'"

    except Exception as e:
        return f"Error writing file '{filename}': {str(e)}"
