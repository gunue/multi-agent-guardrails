"""Test data analyst agent with async database queries."""

import httpx
import asyncio
from uuid import uuid4


async def test_data_analysis():
    """Test data analyst agent with database queries."""

    session_id = f"test_session_{uuid4().hex[:8]}"
    user_id = "test_user_analyst"

    async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=30.0) as client:
        print("\n" + "=" * 60)
        print("TEST: Data Analysis")
        print("=" * 60)

        # Test 1: Revenue query
        print("\n📊 Test 1: Revenue data query")
        response = await client.post("/chat", json={
            "prompt": "Show me the revenue data for this month",
            "user_id": user_id,
            "session_id": session_id,
            "metadata": {"test": "data_query", "query_type": "revenue"}
        })

        result = response.json()
        print(f"\n✓ Agent: {result['agent_name']}")
        print(f"✓ Result:\n{result['result']}")
        print(f"\n📊 Tools Used: {result['tools_used']}")
        print(f"🔄 Handoffs: {result['handoffs']}")
        print(f"💬 Usage: {result['usage']}")

        # Test 2: Top products
        print("\n\n📊 Test 2: Top products query")
        response2 = await client.post("/chat", json={
            "prompt": "What are our top selling products?",
            "user_id": user_id,
            "session_id": session_id,
            "metadata": {"test": "data_query", "query_type": "products"}
        })

        result2 = response2.json()
        print(f"\n✓ Agent: {result2['agent_name']}")
        print(f"✓ Result:\n{result2['result']}")
        print(f"\n📊 Tools Used: {result2['tools_used']}")

        # Test 3: Customer stats
        print("\n\n📊 Test 3: Customer statistics query")
        response3 = await client.post("/chat", json={
            "prompt": "Give me customer statistics for this month",
            "user_id": user_id,
            "session_id": session_id,
            "metadata": {"test": "data_query", "query_type": "customer_stats"}
        })

        result3 = response3.json()
        print(f"\n✓ Agent: {result3['agent_name']}")
        print(f"✓ Result:\n{result3['result']}")
        print(f"\n📊 Tools Used: {result3['tools_used']}")

        print("\n" + "=" * 60)
        print("✅ Data analysis tests completed successfully!")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_data_analysis())
