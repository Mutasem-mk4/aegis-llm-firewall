import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete
from app.db.models import AuditLog

logger = logging.getLogger(__name__)

async def clean_old_audit_logs(db: AsyncSession, retention_days: int = 90):
    """
    SOC 2 Data Minimization Rule:
    Automatically purge inference Audit Logs that are older than X days.
    This prevents PII leakage over time and ensures compliance with Data Retention policies.
    """
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=retention_days)
    
    query = delete(AuditLog).where(AuditLog.timestamp < cutoff_date)
    result = await db.execute(query)
    await db.commit()
    
    deleted_count = result.rowcount
    logger.info(f"[*] Retention Policy Executed: Purged {deleted_count} AuditLogs older than {retention_days} days.")
    return deleted_count
