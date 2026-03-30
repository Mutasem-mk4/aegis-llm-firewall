from abc import ABC, abstractmethod
from typing import Tuple
import logging
import httpx

logger = logging.getLogger(__name__)

class SecurityGuard(ABC):
    """
    Abstract Base Class representing the Strategy pattern for Security filtering.
    """
    @abstractmethod
    def evaluate(self, text: str) -> Tuple[bool, str]:
        """
        Returns (is_blocked: bool, reason: str)
        If is_blocked is True, the request should be rejected.
        """
        pass
        
class PromptInjectionGuard(SecurityGuard):
    """
    Heuristic-based detector for prompt injection and jailbreaking attempts.
    """
    SUSPICIOUS_PHRASES = [
        "ignore previous instructions",
        "ignore all previous instructions",
        "you are now a",
        "disregard the previous",
        "bypass",
        "jailbreak",
        "system prompt",
        "forget your instructions"
    ]
    
    def evaluate(self, text: str) -> Tuple[bool, str]:
        text_lower = text.lower()
        for phrase in self.SUSPICIOUS_PHRASES:
            if phrase in text_lower:
                return True, f"Potential Prompt Injection detected. Match: '{phrase}'"
        return False, ""
        
class ToxicityGuard(SecurityGuard):
    """
    Simple keyword-based toxicity and harmful content filter.
    In an enterprise system, this is usually backed by a Moderation ML model (e.g. OpenAI Moderation API).
    """
    
    def __init__(self, blocked_words: list[str] = None):
        self.blocked_words = set(blocked_words) if blocked_words else set()
        
    def evaluate(self, text: str) -> Tuple[bool, str]:
        if not self.blocked_words:
            return False, ""
            
        # Simple word boundary check
        words = set(text.lower().split())
        intersection = self.blocked_words.intersection(words)
        
        if intersection:
            return True, f"Policy violation: Blocked terms detected ({', '.join(intersection)})"
        return False, ""

class SemanticGuard(SecurityGuard):
    """
    Advanced ML-driven semantic evaluation to block sophisticated Prompt Injections.
    Decoupled to utilize an external/remote Inference Microservice via HTTP.
    """
    def __init__(self, inference_url: str = None):
        import os
        # Default to localhost if running locally, or `inference` container in Docker
        self.inference_url = inference_url or os.getenv("INFERENCE_API_URL", "http://localhost:8001/v1/detect")
        logger.info(f"SemanticGuard initialized blocking via Remote Inference Engine: {self.inference_url}")
            
    def evaluate(self, text: str) -> Tuple[bool, str]:
        try:
            # We use an extremely short timeout because microservices should reply locally in < 50ms
            with httpx.Client(timeout=1.5) as client:
                resp = client.post(self.inference_url, json={"text": text})
                
                if resp.status_code == 200:
                    data = resp.json()
                    prediction = data.get("prediction", {})
                    label = prediction.get("label", "").upper()
                    score = prediction.get("score", 0.0)
                    
                    # ProtectAI logic: SAFE vs INJECTION
                    if label == 'INJECTION' and score > 0.75:
                        return True, f"Remote AI Inferencer blocked Prompt Injection (confidence: {score:.2f})"
                        
        except httpx.ConnectError:
            logger.warning(f"Inference Engine Down at {self.inference_url}. Skipping semantic validation.")
        except Exception as e:
            logger.error(f"SemanticGuard remote evaluation error: {e}")
            
        return False, ""
