import asyncio
import httpx

async def test_auth():
    print("🚀 Testing Authentication on /admin/metrics...")
    async with httpx.AsyncClient() as client:
        # Request without Token (Should fail 401)
        res1 = await client.get("http://localhost:8000/api/admin/metrics")
        print("\n--- Request 1 (No Token) ---")
        print("Status Code:", res1.status_code)
        
        # Login and get Token
        print("\n--- Login (admin/password123) ---")
        res2 = await client.post("http://localhost:8000/api/admin/login", data={"username": "admin", "password": "password123"})
        token = res2.json().get("access_token")
        print("Token Received:", token[:20] + "...")
        
        # Request with Token (Should succeed 200)
        res3 = await client.get("http://localhost:8000/api/admin/metrics", headers={"Authorization": f"Bearer {token}"})
        print("\n--- Request 2 (With Token) ---")
        print("Status Code:", res3.status_code)
        print("Metrics:", res3.json())

if __name__ == "__main__":
    asyncio.run(test_auth())
