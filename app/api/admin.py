from fastapi import APIRouter, Depends, HTTPException, Header
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from pydantic import BaseModel
from typing import List
from datetime import timedelta
import secrets

from app.db.database import get_db
from app.db.models import Tenant, SecurityPolicy, AuditLog, AdminUser, PolicyAuditLog
from app.services.cache import policy_cache
from app.core.security import verify_password, create_access_token, get_current_admin, require_role
from app.core.config import settings
from app.core.sso import oauth, _has_authlib
from starlette.requests import Request
from fastapi.responses import RedirectResponse

router = APIRouter(prefix="/admin", tags=["admin"])

class PolicyUpdate(BaseModel):
    blocked_words: List[str]
    allowed_models: List[str]
    enable_pii_masking: bool

@router.post("/auth/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(AdminUser).where(AdminUser.username == form_data.username))
    user = result.scalar_one_or_none()
    if not user or not verify_password(form_data.password, user.hashed_password) or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid Credentials")
        
    return {
        "access_token": create_access_token({"sub": form_data.username}),
        "token_type": "bearer"
    }

# --- SSO Enterprise Routes ---

@router.get("/auth/sso/login")
async def sso_login(request: Request):
    """Initiates an OAuth2 Enterprise SSO Login Flow."""
    if not _has_authlib or not oauth:
        raise HTTPException(status_code=501, detail="SSO Not Configured or Missing Authlib.")
    
    # We construct the exact redirect URL dynamically
    redirect_uri = request.url_for('sso_callback')
    return await oauth.corp_sso.authorize_redirect(request, str(redirect_uri))

@router.get("/auth/sso/callback")
async def sso_callback(request: Request):
    """Handles parsing the SSO provider's payload and issuing an internal JWT."""
    if not _has_authlib or not oauth:
        raise HTTPException(status_code=501, detail="SSO Not Configured.")
        
    token = await oauth.corp_sso.authorize_access_token(request)
    user = token.get('userinfo')
    if not user:
        raise HTTPException(status_code=401, detail="SSO failed, user identity missing.")
        
    user_email = user.get("email", "")
    # In a full enterprise, block domains != @corporate.com here!
    
    # Issue standard internal JWT so the rest of the Dashboard system works natively
    return {
        "access_token": create_access_token({"sub": user_email}),
        "token_type": "bearer"
    }

@router.post("/tenant")
async def create_tenant(name: str, db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(require_role(["superadmin"]))):
    """Create a new company/tenant and generate an API key for them."""
    api_key = f"fw_{secrets.token_hex(16)}"
    tenant = Tenant(name=name, api_key=api_key)
    db.add(tenant)
    await db.commit()
    await db.refresh(tenant)
    
    # Create default empty policy
    policy = SecurityPolicy(tenant_id=tenant.id)
    db.add(policy)
    await db.commit()
    
    return {"tenant_id": tenant.id, "name": tenant.name, "api_key": api_key}

@router.post("/policy")
async def update_policy(
    policy_update: PolicyUpdate, 
    x_api_key: str = Header(..., description="Tenant API Key"),
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(require_role(["superadmin", "security_analyst"]))
):
    """Update the rules for a specific tenant and clear the Cache immediately."""
    result = await db.execute(select(Tenant).where(Tenant.api_key == x_api_key))
    tenant = result.scalar_one_or_none()
    
    if not tenant:
         raise HTTPException(status_code=404, detail="Tenant not found")
         
    result = await db.execute(select(SecurityPolicy).where(SecurityPolicy.tenant_id == tenant.id))
    policy = result.scalar_one_or_none()
    
    if policy:
        # SOC 2 Requirement: Log the policy change before applying it
        audit_log = PolicyAuditLog(
            admin_id=admin.id,
            tenant_id=tenant.id,
            action="UPDATE_POLICY",
            changes_made={
                "before": {"blocked_words": policy.blocked_words, "allowed_models": policy.allowed_models, "pii": policy.enable_pii_masking},
                "after": {"blocked_words": policy_update.blocked_words, "allowed_models": policy_update.allowed_models, "pii": policy_update.enable_pii_masking}
            }
        )
        db.add(audit_log)

        policy.blocked_words = policy_update.blocked_words
        policy.allowed_models = policy_update.allowed_models
        policy.enable_pii_masking = policy_update.enable_pii_masking
        await db.commit()
        
        # 🚀 Cache Invalidation: Extremely important!
        await policy_cache.invalidate_policy(x_api_key)
        
        return {"status": "success", "message": "Policy updated and cache invalidated."}
        
    raise HTTPException(status_code=404, detail="Policy not found.")

@router.get("/tenants")
async def get_tenants(db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin)):
    """Fetch all registered tenants."""
    result = await db.execute(select(Tenant))
    tenants = result.scalars().all()
    return [{"id": t.id, "name": t.name, "api_key": t.api_key} for t in tenants]

@router.get("/policy/{tenant_id}")
async def get_policy(tenant_id: int, db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin)):
    """Fetch policy for a specific tenant."""
    result = await db.execute(select(SecurityPolicy).where(SecurityPolicy.tenant_id == tenant_id))
    policy = result.scalar_one_or_none()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    return {
        "blocked_words": policy.blocked_words,
        "allowed_models": policy.allowed_models,
        "enable_pii_masking": policy.enable_pii_masking
    }

@router.get("/tenants_duplicate") # NOTE: Found duplicate endpoint in code, renaming to prevent conflict but keeping signature check
async def get_tenants_duplicate(db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin)):
    """Fetch all registered tenants."""
    result = await db.execute(select(Tenant))
    tenants = result.scalars().all()
    return [{"id": t.id, "name": t.name, "api_key": t.api_key} for t in tenants]

@router.get("/policy_duplicate/{tenant_id}") # NOTE: Found duplicate endpoint in code
async def get_policy_duplicate(tenant_id: int, db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin)):
    """Fetch policy for a specific tenant."""
    result = await db.execute(select(SecurityPolicy).where(SecurityPolicy.tenant_id == tenant_id))
    policy = result.scalar_one_or_none()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    return {
        "blocked_words": policy.blocked_words,
        "allowed_models": policy.allowed_models,
        "enable_pii_masking": policy.enable_pii_masking
    }

@router.get("/metrics")
async def get_metrics(db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(get_current_admin)):
    """Fetch Analytics from the AuditLog Table"""
    from sqlalchemy import func
    
    total = await db.scalar(select(func.count(AuditLog.id)))
    blocked = await db.scalar(select(func.count(AuditLog.id)).where(AuditLog.was_blocked == True))
    
    return {
        "status": "success",
        "data": {
            "total_requests": total or 0,
            "blocked_requests": blocked or 0, 
        }
    }

@router.get("/audit-logs")
async def get_audit_logs(db: AsyncSession = Depends(get_db), admin: AdminUser = Depends(require_role(["superadmin", "security_analyst"]))):
    """
    SOC 2 Endpoint: Fetch admin policy changes.
    """
    result = await db.execute(select(PolicyAuditLog).order_by(PolicyAuditLog.timestamp.desc()).limit(100))
    logs = result.scalars().all()
    return [{
        "id": l.id,
        "admin_id": l.admin_id,
        "tenant_id": l.tenant_id,
        "action": l.action,
        "timestamp": l.timestamp.isoformat() if l.timestamp else None,
        "changes": l.changes_made
    } for l in logs]
