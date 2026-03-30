from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, JSON, DateTime, Float
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime, timezone

Base = declarative_base()

class Tenant(Base):
    __tablename__ = "tenants"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False)
    api_key = Column(String(128), unique=True, index=True, nullable=False)
    is_active = Column(Boolean, default=True)
    
    # 1-to-1 relationship to policy
    policy = relationship("SecurityPolicy", back_populates="tenant", uselist=False, cascade="all, delete-orphan")
    # 1-to-many relationship to audit logs
    audit_logs = relationship("AuditLog", back_populates="tenant", cascade="all, delete-orphan")

class SecurityPolicy(Base):
    __tablename__ = "security_policies"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), unique=True, nullable=False)
    
    blocked_words = Column(JSON, default=list)  # list of strings
    allowed_models = Column(JSON, default=list) # list of strings
    enable_pii_masking = Column(Boolean, default=True)
    max_requests_per_day = Column(Integer, default=1000)
    
    tenant = relationship("Tenant", back_populates="policy")

class AuditLog(Base):
    """
    Records every handled request for accounting and compliance tracing.
    """
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), index=True, nullable=False)
    
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    model_used = Column(String(255), nullable=True)
    
    pii_entities_masked = Column(Integer, default=0)
    was_blocked = Column(Boolean, default=False)
    block_reason = Column(String(512), nullable=True)
    latency_ms = Column(Float, default=0.0)
    
    # FinOps Tracking
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_cost_usd = Column(Float, default=0.0)
    
    tenant = relationship("Tenant", back_populates="audit_logs")

class AdminUser(Base):
    __tablename__ = "admin_users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(512), nullable=False)
    role = Column(String(64), default="viewer")  # "superadmin", "security_analyst", "viewer"
    is_active = Column(Boolean, default=True)

class PolicyAuditLog(Base):
    """
    SOC 2 Requirement: Records who changed security policies, when, and exactly what changed.
    """
    __tablename__ = "policy_audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    admin_id = Column(Integer, ForeignKey("admin_users.id"), nullable=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    action = Column(String(128), nullable=False)
    
    changes_made = Column(JSON, nullable=True)
    
    admin = relationship("AdminUser")
    tenant = relationship("Tenant")
