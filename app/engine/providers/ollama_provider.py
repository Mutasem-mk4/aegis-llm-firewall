import httpx
from typing import Dict, Any, AsyncGenerator
from app.engine.providers.base import LLMProvider

class OllamaProvider(LLMProvider):
    """
    Local LLM Provider using Ollama.
    Connects to the local API and maps responses back into the OpenAI schema so the rest of the Pipeline doesn't notice the difference.
    """
    
    def __init__(self, model_name: str = "llama3.1:latest", url: str = "http://localhost:11434/api/chat"):
        self.url = url
        self.model_name = model_name
        
    async def chat_completion(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        
        # Format the request specifically for Ollama's Chat endpoint
        ollama_payload = {
            "model": self.model_name,
            "messages": payload.get("messages", []),
            "stream": False,
            "options": {
                "temperature": payload.get("temperature", 0.7)
            }
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    self.url,
                    json=ollama_payload,
                    timeout=180.0  # Local models can take a moment to generate or load into RAM
                )
                response.raise_for_status()
                
                ollama_res = response.json()
                
                # Map Ollama's response format back to OpenAI's format to preserve contract
                openai_format_response = {
                    "id": "chatcmpl-local-ollama",
                    "object": "chat.completion",
                    "created": 0,
                    "model": self.model_name,
                    "choices": [
                        {
                            "index": 0,
                            "message": ollama_res.get("message", {"role": "assistant", "content": ""}),
                            "finish_reason": "stop"
                        }
                    ],
                    "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
                }
                
                return openai_format_response
                
            except httpx.ConnectError:
                raise ValueError("Ollama Connection Error: Could not connect to localhost:11434. Is Ollama running?")
            except Exception as e:
                raise ValueError(f"Ollama API Error: {str(e)}")

    async def stream_chat_completion(self, payload: Dict[str, Any]) -> AsyncGenerator[str, None]:
        import json
        ollama_payload = {
            "model": self.model_name,
            "messages": payload.get("messages", []),
            "stream": True,
            "options": {"temperature": payload.get("temperature", 0.7)}
        }
        
        async with httpx.AsyncClient() as client:
            try:
                async with client.stream("POST", self.url, json=ollama_payload, timeout=180.0) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if line:
                            data = json.loads(line)
                            yield data.get("message", {}).get("content", "")
            except httpx.ConnectError:
                yield "Ollama Connection Error: Is Ollama running locally?"
            except Exception as e:
                yield f"Error: {str(e)}"
