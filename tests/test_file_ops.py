"""Test file manager agent with context tracking."""

import httpx
import asyncio
from uuid import uuid4


async def test_file_operations():
    """Test file manager agent with context tracking."""

    session_id = f"test_session_{uuid4().hex[:8]}"
    user_id = "test_user_files"

    async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=30.0) as client:
        print("\n" + "=" * 60)
        print("TEST: File Operations")
        print("=" * 60)

        # Test 1: Write file
        print("\n📝 Test 1: Write file")
        response = await client.post("/chat", json={
            "prompt": "Write a file called 'test_note.txt' with the content 'Hello from multi-agent system! This is a test file.'",
            "user_id": user_id,
            "session_id": session_id,
            "metadata": {"test": "file_ops", "operation": "write"}
        })

        result = response.json()
        print(f"\n✓ Agent: {result['agent_name']}")
        print(f"✓ Result:\n{result['result']}")
        print(f"\n📊 Tools Used: {result['tools_used']}")
        print(f"🔄 Handoffs: {result['handoffs']}")
        print(f"📁 Files Accessed: {result['metadata']['context_files_accessed']}")
        print(f"📄 Last Written: {result['metadata']['last_file_written']}")

        # Test 2: Read file back
        print("\n\n📖 Test 2: Read file")
        response2 = await client.post("/chat", json={
            "prompt": "Read the contents of test_note.txt",
            "user_id": user_id,
            "session_id": session_id,
            "metadata": {"test": "file_ops", "operation": "read"}
        })

        result2 = response2.json()
        print(f"\n✓ Agent: {result2['agent_name']}")
        print(f"✓ Result:\n{result2['result']}")
        print(f"\n📊 Tools Used: {result2['tools_used']}")
        print(f"📁 Files Accessed: {result2['metadata']['context_files_accessed']}")
        print(f"📄 Last Read: {result2['metadata']['last_file_read']}")

        # Test 3: Write another file
        print("\n\n📝 Test 3: Write summary file")
        response3 = await client.post("/chat", json={
            "prompt": "Create a file called 'summary.txt' with a summary of today's activities",
            "user_id": user_id,
            "session_id": session_id,
            "metadata": {"test": "file_ops", "operation": "write"}
        })

        result3 = response3.json()
        print(f"\n✓ Agent: {result3['agent_name']}")
        print(f"✓ Result:\n{result3['result']}")
        print(f"\n📊 Tools Used: {result3['tools_used']}")
        print(f"📁 All Files Accessed in Session: {result3['metadata']['context_files_accessed']}")

        print("\n" + "=" * 60)
        print("✅ File operations tests completed successfully!")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_file_operations())
