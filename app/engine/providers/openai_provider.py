import httpx
from typing import Dict, Any
from app.engine.providers.base import LLMProvider
from app.core.config import settings

class OpenAIProvider(LLMProvider):
    """
    OpenAI implementation of the LLMProvider using httpx for async requests.
    """
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.base_url = "https://api.openai.com/v1/chat/completions"
        
    async def chat_completion(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY is not set in environment.")
            
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.base_url,
                json=payload,
                headers=headers,
                timeout=60.0
            )
            
            # If OpenAI returns an error (e.g., rate limit, out of quota, invalid key)
            if response.status_code != 200:
                error_msg = response.text
                try:
                    error_msg = response.json().get('error', {}).get('message', response.text)
                except Exception:
                    pass
                raise ValueError(f"OpenAI API Error ({response.status_code}): {error_msg}")
            
            return response.json()
