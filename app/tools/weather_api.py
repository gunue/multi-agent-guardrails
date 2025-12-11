"""Weather API tool for getting current weather information."""

from agents import function_tool
from typing import Annotated
from pydantic import BaseModel


class WeatherData(BaseModel):
    """Weather information for a city."""
    city: str
    temperature: float
    conditions: str
    humidity: int
    forecast: str


@function_tool
def get_current_weather(
    city: Annotated[str, "The city to get weather for"],
    units: Annotated[str, "Temperature units: 'celsius' or 'fahrenheit'"] = "celsius"
) -> str:
    """
    Get current weather information for a city.

    This is a mock implementation that returns simulated weather data.
    In production, this would call a real weather API.

    Args:
        city: The name of the city
        units: Temperature units (celsius or fahrenheit)

    Returns:
        Formatted weather information string
    """
    # Mock weather data
    temperature = 22.5 if units == "celsius" else 72.5
    conditions = "Partly cloudy"
    humidity = 65
    forecast = "Clear skies expected tomorrow"

    return f"""Weather in {city}:
- Temperature: {temperature}°{'C' if units == 'celsius' else 'F'}
- Conditions: {conditions}
- Humidity: {humidity}%
- Forecast: {forecast}"""
