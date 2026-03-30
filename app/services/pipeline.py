from typing import Dict, Any, List, AsyncGenerator
from app.engine.detectors.base import PIIExtractor
from app.engine.detectors.security import SecurityGuard
from app.engine.anonymizer.vault import RequestVault
from app.engine.providers.base import LLMProvider
from app.schemas.firewall import ChatCompletionRequest

class FirewallPipeline:
    """
    The Core Orchestrator of the LLM Firewall.
    Coordinates Security Checks -> PII Masking -> LLM Call -> PII Unmasking.
    """
    def __init__(
        self, 
        pii_extractors: List[PIIExtractor],
        security_guards: List[SecurityGuard],
        llm_provider: LLMProvider
    ):
        self.pii_extractors = pii_extractors
        self.security_guards = security_guards
        self.llm_provider = llm_provider
        
    async def process_chat_request(self, request: ChatCompletionRequest) -> Dict[str, Any]:
        """
        Processes an incoming OpenAI-compatible ChatCompletion request.
        """
        vault = RequestVault()
        
        # 1. Evaluate Security Guards (Prompt Injection, Toxicity) on all messages
        for message in request.messages:
            for guard in self.security_guards:
                is_blocked, reason = guard.evaluate(message.content)
                if is_blocked:
                    # In a production FastAPI app, this would be an HTTPException
                    raise ValueError(f"Request blocked by Firewall: {reason}")
                    
        # 2. Extract and Anonymize PII
        anonymized_messages = []
        for message in request.messages:
            content = message.content
            
            # Aggregate entities from all configured extractors
            all_entities = []
            for extractor in self.pii_extractors:
                entities = extractor.analyze(content)
                all_entities.extend(entities)
                
            # Note: In a true production system, you need to merge overlapping entities here.
            # We assume non-overlapping for the basic MVP.
            
            # Anonymize if entities exist
            if all_entities:
                content = vault.anonymize(content, all_entities)
                
            anonymized_messages.append({"role": message.role, "content": content})
            
        # 3. Create the payload for the LLM Provider using the anonymized messages
        llm_payload = {
            "model": request.model,
            "messages": anonymized_messages,
            "temperature": request.temperature
        }
        
        # 4. Call the LLM Provider
        llm_response = await self.llm_provider.chat_completion(llm_payload)
        
        # 5. De-anonymize the returned response
        if "choices" in llm_response and isinstance(llm_response["choices"], list):
            for choice in llm_response["choices"]:
                if "message" in choice and "content" in choice["message"] and choice["message"]["content"]:
                    original_content = choice["message"]["content"]
                    restored_content = vault.deanonymize(original_content)
                    choice["message"]["content"] = restored_content
                    
        # 6. Return the safe, restored response to the user
        return llm_response

    async def stream_chat_request(self, request: ChatCompletionRequest) -> AsyncGenerator[str, None]:
        from app.engine.streaming import StreamBufferMonitor
        """Streaming orchestration with Stateful Buffering."""
        vault = RequestVault()
        
        # 1. Guards
        for message in request.messages:
            for guard in self.security_guards:
                is_blocked, reason = guard.evaluate(message.content)
                if is_blocked:
                    yield f"Blocked by SecurityGuard: {reason}"
                    return
                    
        # 2. Extract and Anonymize PII
        anonymized_messages = []
        for message in request.messages:
            content = message.content
            all_entities = []
            for extractor in self.pii_extractors:
                all_entities.extend(extractor.analyze(content))
                
            if all_entities:
                content = vault.anonymize(content, all_entities)
                
            anonymized_messages.append({"role": message.role, "content": content})
            
        # 3. Proxy to LLM
        llm_payload = {
            "model": request.model,
            "messages": anonymized_messages,
            "temperature": request.temperature
        }
        
        llm_stream = self.llm_provider.stream_chat_completion(llm_payload)
        
        # 4. Deanonymize via Stream Monitor (Real-time token replacement!)
        monitor = StreamBufferMonitor(vault)
        async for safe_chunk in monitor.process_stream(llm_stream):
            yield safe_chunk
