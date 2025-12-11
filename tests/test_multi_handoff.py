"""Test complex scenario with multiple agent handoffs."""

import httpx
import asyncio
from uuid import uuid4


async def test_multi_handoff():
    """Test complex scenario requiring multiple agent handoffs."""

    session_id = f"test_session_{uuid4().hex[:8]}"
    user_id = "test_user_complex"

    async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=90.0) as client:
        print("\n" + "=" * 70)
        print("TEST: Multi-Agent Handoff - Complex Scenario")
        print("=" * 70)

        # Complex query requiring multiple specialists
        print("\n🎯 Complex request requiring multiple agents:\n")
        prompt = """I need help with the following tasks:
1. Check the weather in San Francisco
2. Get our top 3 selling products from the database
3. Write all this information to a file called 'daily_summary.txt'

Please handle all of these tasks."""

        print(f"Prompt: {prompt}")

        response = await client.post("/chat", json={
            "prompt": prompt,
            "user_id": user_id,
            "session_id": session_id,
            "metadata": {"test": "multi_handoff", "complexity": "high"}
        })

        result = response.json()

        print("\n" + "-" * 70)
        print("RESULTS:")
        print("-" * 70)

        print(f"\n✓ Final Agent: {result['agent_name']}")
        print(f"\n✓ Complete Result:\n{result['result']}")

        print(f"\n📊 All Handoffs:")
        for i, handoff in enumerate(result['handoffs'], 1):
            print(f"  {i}. {handoff}")

        print(f"\n🔧 All Tools Used:")
        for i, tool in enumerate(result['tools_used'], 1):
            print(f"  {i}. {tool}")

        print(f"\n💬 Token Usage:")
        print(f"  - Total Requests: {result['usage']['requests']}")
        print(f"  - Input Tokens: {result['usage']['input_tokens']}")
        print(f"  - Output Tokens: {result['usage']['output_tokens']}")
        print(f"  - Total Tokens: {result['usage']['total_tokens']}")

        print(f"\n🔍 Observability Info:")
        print(f"  - Session ID: {result['session_id']}")
        print(f"  - Trace ID: {result['trace_id']}")
        print(f"  - User ID: {result['user_id']}")

        print(f"\n📁 File Operations:")
        print(f"  - Files Accessed: {result['metadata']['context_files_accessed']}")
        print(f"  - Last Written: {result['metadata']['last_file_written']}")

        print("\n" + "=" * 70)
        print("✅ Multi-handoff complex test completed successfully!")
        print(f"📊 Check Langfuse UI for complete trace visualization")
        print("=" * 70)


if __name__ == "__main__":
    asyncio.run(test_multi_handoff())
