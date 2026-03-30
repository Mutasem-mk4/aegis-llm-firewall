from abc import ABC, abstractmethod
from typing import Dict, Any

class LLMProvider(ABC):
    """
    Abstract Base Class for LLM Providers.
    Allows swapping OpenAI with Anthropic, Local OS Models (Ollama), etc.
    """
    @abstractmethod
    async def chat_completion(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Send the sanitized request payload to the LLM and return the raw response JSON.
        """
        pass
