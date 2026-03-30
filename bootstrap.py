import asyncio
import httpx

async def bootstrap():
    print("Setting up first tenant...")
    async with httpx.AsyncClient() as client:
        # Create a new tenant
        res = await client.post("http://localhost:8000/api/admin/tenant?name=Company_A")
        data = res.json()
        api_key = data["api_key"]
        print(f"✅ Created Tenant. Your API KEY is: {api_key}")
        
        # Update their policy
        policy = {
            "blocked_words": ["hack", "illegal"],
            "allowed_models": ["llama3.1:latest"],
            "enable_pii_masking": True
        }
        res2 = await client.post(
            "http://localhost:8000/api/admin/policy",
            headers={"x-api-key": api_key},
            json=policy
        )
        print("✅ Updated Policy:", res2.json())
        
        # Test Chat with the Key
        with open("test.py", "r") as f:
            content = f.read()
        
        # We modify test.py to use this new api key instead of needing one manually!
        new_content = content.replace(
            'async with httpx.AsyncClient() as client:',
            f'async with httpx.AsyncClient() as client:\n            client.headers.update({{"x-api-key": "{api_key}"}})'
        )
        with open("test.py", "w") as f:
            f.write(new_content)
            
        print("✅ Updated test.py to use the new API Key.")

if __name__ == "__main__":
    asyncio.run(bootstrap())
