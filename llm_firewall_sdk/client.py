import httpx
from typing import List, Dict, Any, Generator

class FirewallClient:
    """
    Enterprise LLM Firewall SDK.
    Acts as a secure proxy replacement for the standard OpenAI Python Client.
    """
    def __init__(self, api_key: str, base_url: str = "http://localhost:8000/api/v1"):
        """
        Initialize the Firewall Client.
        :param api_key: Tenant API Key managed by the CISO Dashboard.
        :param base_url: The URL where the Gateway is hosted.
        """
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {"x-api-key": self.api_key}

    def chat_completions_create(self, model: str, messages: List[Dict[str, str]], stream: bool = False) -> Any:
        """
        Send a chat completion request through the Firewall Vault.
        """
        payload = {
            "model": model,
            "messages": messages,
            "stream": stream
        }
        
        if stream:
            # Return an SSE Generator that yields safe tokens dynamically
            def _stream_gen() -> Generator[str, None, None]:
                try:
                    with httpx.stream("POST", f"{self.base_url}/chat/completions", headers=self.headers, json=payload, timeout=30.0) as response:
                        if response.status_code != 200:
                            raise Exception(f"Streaming blocked by Firewall: {response.read().decode('utf-8')}")
                        for chunk in response.iter_text():
                            if chunk:
                                yield chunk
                except Exception as e:
                    raise Exception(f"Firewall Connection Error: {e}")
            return _stream_gen()
            
        else:
            # Synchronous Request
            try:
                response = httpx.post(f"{self.base_url}/chat/completions", headers=self.headers, json=payload, timeout=60.0)
                if response.status_code != 200:
                    raise Exception(f"Proxy Blocked Request: {response.text}")
                return response.json()
            except Exception as e:
                raise Exception(f"Firewall Connection Error: {e}")
