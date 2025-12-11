"""Test research agent with web search."""

import httpx
import asyncio
from uuid import uuid4


async def test_research():
    """Test research agent with web search tool."""

    session_id = f"test_session_{uuid4().hex[:8]}"
    user_id = "test_user_research"

    async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=60.0) as client:
        print("\n" + "=" * 60)
        print("TEST: Research & Web Search")
        print("=" * 60)

        # Test: Web search query
        print("\n🔍 Test: Web search for AI news")
        response = await client.post("/chat", json={
            "prompt": "Search for recent news about artificial intelligence developments",
            "user_id": user_id,
            "session_id": session_id,
            "metadata": {"test": "research", "topic": "ai_news"}
        })

        result = response.json()
        print(f"\n✓ Agent: {result['agent_name']}")
        print(f"✓ Result (first 500 chars):\n{result['result'][:500]}...")
        print(f"\n📊 Tools Used: {result['tools_used']}")
        print(f"🔄 Handoffs: {result['handoffs']}")
        print(f"💬 Usage: {result['usage']}")
        print(f"🔍 Trace ID: {result['trace_id']}")

        print("\n" + "=" * 60)
        print("✅ Research test completed successfully!")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_research())
