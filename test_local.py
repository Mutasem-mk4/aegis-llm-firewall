import asyncio
from app.schemas.firewall import ChatCompletionRequest
from app.api.routes import create_chat_completion

async def main():
    payload = {
        "model": "gpt-3.5-turbo",
        "messages": [
            {
                "role": "user",
                "content": "Hi! Email: test@test.com"
            }
        ],
        "temperature": 0.7
    }
    request = ChatCompletionRequest(**payload)
    try:
        res = await create_chat_completion(request)
        print("Success:")
        print(res)
    except Exception as e:
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
