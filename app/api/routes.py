from fastapi import APIRouter, HTTPException, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
import time

from app.schemas.firewall import ChatCompletionRequest
from app.engine.detectors.regex_ import RegexPIIExtractor
from app.engine.detectors.presidio import PresidioPIIExtractor
from app.engine.detectors.security import PromptInjectionGuard, ToxicityGuard, SemanticGuard
from app.engine.providers.ollama_provider import OllamaProvider

# Initialize Semantic Guard ML model ONCE globally to prevent download/latency per request
semantic_guard = SemanticGuard()
from app.services.pipeline import FirewallPipeline
from app.db.database import get_db
from app.db.models import Tenant, SecurityPolicy, AuditLog
from app.services.cache import policy_cache

router = APIRouter()

@router.post("/v1/chat/completions")
async def create_chat_completion(
    request: ChatCompletionRequest,
    x_api_key: str = Header(..., description="Tenant API Key"),
    db: AsyncSession = Depends(get_db)
):
    start_time = time.time()
    
    # 1. Fetch Policy (Cache -> DB)
    policy_data = await policy_cache.get_policy(x_api_key)
    
    tenant_id = None
    if not policy_data:
        # Cache Miss: Fetch from DB
        result = await db.execute(
            select(Tenant, SecurityPolicy)
            .join(SecurityPolicy, Tenant.id == SecurityPolicy.tenant_id)
            .where(Tenant.api_key == x_api_key)
        )
        row = result.first()
        if not row:
            raise HTTPException(status_code=401, detail="Invalid Firewall API Key")
            
        tenant, policy = row
        tenant_id = tenant.id
        policy_data = {
            "tenant_id": tenant.id,
            "blocked_words": policy.blocked_words,
            "allowed_models": policy.allowed_models,
            "enable_pii_masking": policy.enable_pii_masking
        }
        await policy_cache.set_policy(x_api_key, policy_data)
    else:
        tenant_id = policy_data["tenant_id"]

    try:
        # 2. Configure Dynamic Guards based on Tenant Policy
        pii_extractors = []
        if policy_data.get("enable_pii_masking"):
            pii_extractors = [RegexPIIExtractor(), PresidioPIIExtractor()]
            
        security_guards = [
            PromptInjectionGuard(), 
            ToxicityGuard(blocked_words=policy_data.get("blocked_words", [])),
            semantic_guard
        ]
        
        provider = OllamaProvider(model_name=request.model)
        
        pipeline = FirewallPipeline(
            pii_extractors=pii_extractors,
            security_guards=security_guards,
            llm_provider=provider
        )
        
        # 3. Process LLM Request
        if request.stream:
            from fastapi.responses import StreamingResponse
            
            async def event_generator():
                chunks = 0
                async for chunk in pipeline.stream_chat_request(request):
                    chunks += 1
                    yield chunk
                    
                # Log usage AFTER stream finishes
                cost = chunks * 0.002 / 1000
                log = AuditLog(
                    tenant_id=tenant_id,
                    model_used=request.model,
                    pii_entities_masked=0,
                    was_blocked=False,
                    latency_ms=round((time.time() - start_time) * 1000),
                    prompt_tokens=0,
                    completion_tokens=chunks,
                    total_cost_usd=cost
                )
                db.add(log)
                await db.commit()
            
            return StreamingResponse(event_generator(), media_type="text/plain")
            
        else:
            response = await pipeline.process_chat_request(request)
            
            # Extract tokenizer usage and compute MVP cost
            usage = response.get("usage", {})
            prompt_tokens = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)
            cost = (prompt_tokens * 0.001 / 1000) + (completion_tokens * 0.002 / 1000)
            
            # 4. Log Success Audit
            log = AuditLog(
                tenant_id=tenant_id,
                model_used=request.model,
                pii_entities_masked=0, 
                was_blocked=False,
                latency_ms=round((time.time() - start_time) * 1000),
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_cost_usd=cost
            )
            db.add(log)
            await db.commit()
            
            return response
        
    except ValueError as e:
        # 5. Log Blocked Request
        log = AuditLog(
            tenant_id=tenant_id,
            model_used=request.model,
            was_blocked=True,
            block_reason=str(e),
            latency_ms=round((time.time() - start_time) * 1000)
        )
        db.add(log)
        await db.commit()
        raise HTTPException(status_code=400, detail=str(e))
