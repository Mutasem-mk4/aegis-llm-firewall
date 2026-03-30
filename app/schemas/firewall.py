from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class Message(BaseModel):
    role: str = Field(..., description="The role of the message sender (system, user, assistant)")
    content: str = Field(..., description="The content of the message")

class ChatCompletionRequest(BaseModel):
    model: str = Field(default="gpt-3.5-turbo", description="The LLM model to use")
    messages: List[Message] = Field(..., description="The conversation history")
    temperature: Optional[float] = 0.7
    stream: bool = False
    
class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[Dict[str, Any]]
    usage: Dict[str, Any]
    
class FirewallMetrics(BaseModel):
    pii_entities_masked: int
    prompt_injections_blocked: int
    latency_ms: float
