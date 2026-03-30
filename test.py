import httpx
import asyncio

async def test_firewall():
    print("🚀 Starting Firewall Test with Local Ollama...")
    url = "http://localhost:8000/api/v1/chat/completions"
    
    # Notice the sensitive data in the prompt!
    payload = {
        "model": "llama3.1:latest",
        "messages": [
            {
                "role": "user",
                "content": "Hi! My secret company email is admin@company.com and my corporate card is 4532 1122 3344 5566. Could you tell me what the domain of my email address is?"
            }
        ],
        "temperature": 0.7
    }
    
    print("\n📤 Sending Request with PII (Email & Credit Card)...")
    
    try:
        async with httpx.AsyncClient() as client:
            client.headers.update({"x-api-key": "fw_e72b03777ee8662a7dc87a963c1879fb"})
            response = await client.post(url, json=payload, timeout=60.0)
            
            print(f"\n✅ Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print("\n🤖 Final Response from LLM Firewall (De-anonymized):")
                if "choices" in data and len(data["choices"]) > 0:
                    print(f">>> {data['choices'][0]['message']['content']}")
                else:
                    print(data)
            else:
                print(f"Error: {response.text}")
                
    except Exception as e:
        print(f"Connection Error: {e}\n(Make sure the uvicorn server is running on port 8000!)")

if __name__ == "__main__":
    asyncio.run(test_firewall())
