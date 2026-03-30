import sqlite3
import httpx
import asyncio
import sys

async def test_streaming_firewall():
    # 1. Fetch Dynamic API Key from Persistence Layer
    try:
        conn = sqlite3.connect("firewall.db")
        cursor = conn.cursor()
        cursor.execute("SELECT api_key FROM tenants LIMIT 1")
        row = cursor.fetchone()
        api_key = row[0]
    except Exception as e:
        print("Could not fetch API Key from DB. Did you run bootstrap.py?")
        return

    # 2. Configure SSE Request
    url = "http://localhost:8000/api/v1/chat/completions"
    headers = {"x-api-key": api_key, "Content-Type": "application/json"}
    payload = {
        "model": "gpt-3.5-turbo",
        "messages": [
            {"role": "user", "content": "My secret CEO email is secretceo@company.com and credit card is 4532 1122 3344 5566, what should I eat for lunch?"}
        ],
        "stream": True # Trigger the Stateful Buffer Architecture!
    }
    
    print("\n🚀 Initiating Real-Time PII Streaming Request...\n")
    print("--------------------------------------------------")
    
    # 3. Stream output word-by-word with instantaneous De-anonymization
    async with httpx.AsyncClient() as client:
        try:
            async with client.stream("POST", url, headers=headers, json=payload, timeout=120.0) as response:
                if response.status_code != 200:
                    text = await response.aread()
                    print(f"Error {response.status_code}: {text}")
                    return
                
                # Fetch text chunk by chunk as it arrives from the sliding window buffer!
                async for chunk in response.aiter_text():
                    print(chunk, end="", flush=True)
        except httpx.ConnectError:
            print("\n❌ Server is offline! Run: uvicorn app.main:app --reload --port 8000")

    print("\n\n--------------------------------------------------")
    print("✅ Streaming Complete!")

if __name__ == "__main__":
    asyncio.run(test_streaming_firewall())
