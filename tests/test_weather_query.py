"""Test weather specialist agent with tool usage."""

import httpx
import asyncio
from uuid import uuid4


async def test_weather_query():
    """Test weather specialist routing and tool usage."""

    session_id = f"test_session_{uuid4().hex[:8]}"
    user_id = "test_user_weather"

    async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=30.0) as client:
        print("\n" + "=" * 60)
        print("TEST: Weather Query")
        print("=" * 60)

        # Test 1: Simple weather query
        print("\n📍 Test 1: Simple weather query for Tokyo")
        response = await client.post("/chat", json={
            "prompt": "What's the weather like in Tokyo?",
            "user_id": user_id,
            "session_id": session_id,
            "metadata": {"test": "weather_query", "scenario": "simple"}
        })

        result = response.json()
        print(f"\n✓ Agent: {result['agent_name']}")
        print(f"✓ Result:\n{result['result']}")
        print(f"\n📊 Tools Used: {result['tools_used']}")
        print(f"🔄 Handoffs: {result['handoffs']}")
        print(f"💬 Usage: {result['usage']}")
        print(f"🔍 Trace ID: {result['trace_id']}")

        # Test 2: Multi-city comparison
        print("\n\n📍 Test 2: Multi-city weather comparison")
        response2 = await client.post("/chat", json={
            "prompt": "Compare the weather in New York and London",
            "user_id": user_id,
            "session_id": session_id,
            "metadata": {"test": "weather_query", "scenario": "comparison"}
        })

        result2 = response2.json()
        print(f"\n✓ Agent: {result2['agent_name']}")
        print(f"✓ Result:\n{result2['result']}")
        print(f"\n📊 Tools Used: {result2['tools_used']}")
        print(f"🔄 Handoffs: {result2['handoffs']}")

        print("\n" + "=" * 60)
        print("✅ Weather tests completed successfully!")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_weather_query())
