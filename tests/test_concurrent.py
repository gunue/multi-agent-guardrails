"""Test concurrent requests to verify observability isolation."""

import httpx
import asyncio
from uuid import uuid4


async def test_concurrent_requests():
    """Test multiple concurrent requests with different users/sessions."""

    async def make_request(prompt: str, user_id: str, request_num: int):
        """Make a single request to the chat endpoint."""
        session_id = f"session_{uuid4().hex[:8]}"

        async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=45.0) as client:
            try:
                response = await client.post("/chat", json={
                    "prompt": prompt,
                    "user_id": user_id,
                    "session_id": session_id,
                    "metadata": {"test": "concurrent", "request": request_num}
                })
                return response.json(), None
            except Exception as e:
                return None, str(e)

    print("\n" + "=" * 70)
    print("TEST: Concurrent Requests - Observability Isolation")
    print("=" * 70)

    # Create 5 concurrent requests with different prompts
    requests = [
        ("What's the weather in Paris?", "user_1", 1),
        ("Show me revenue data", "user_2", 2),
        ("What's the weather in London?", "user_3", 3),
        ("Get top products", "user_4", 4),
        ("What's the weather in Berlin?", "user_5", 5),
    ]

    print(f"\n🚀 Starting {len(requests)} concurrent requests...")
    print("-" * 70)

    # Execute all requests concurrently
    tasks = [make_request(prompt, user_id, num) for prompt, user_id, num in requests]
    results = await asyncio.gather(*tasks)

    # Display results
    print("\n📊 RESULTS:")
    print("-" * 70)

    successful = 0
    failed = 0

    for i, (result, error) in enumerate(results, 1):
        print(f"\nRequest {i}:")
        if error:
            print(f"  ❌ Error: {error}")
            failed += 1
        elif result:
            print(f"  ✓ User: {result['user_id']}")
            print(f"  ✓ Session: {result['session_id']}")
            print(f"  ✓ Trace ID: {result['trace_id']}")
            print(f"  ✓ Agent: {result['agent_name']}")
            print(f"  ✓ Tools: {', '.join(result['tools_used']) if result['tools_used'] else 'None'}")
            print(f"  ✓ Tokens: {result['usage']['total_tokens']}")
            successful += 1

    print("\n" + "=" * 70)
    print(f"✅ Concurrent test completed!")
    print(f"   - Successful: {successful}/{len(requests)}")
    print(f"   - Failed: {failed}/{len(requests)}")
    print("\n📊 Check Langfuse UI to verify:")
    print("   - Each request has a unique trace")
    print("   - Proper session and user attribution")
    print("   - No data leakage between requests")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(test_concurrent_requests())
