"""Append-only audit logger for all trade actions and decisions."""

from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit import AuditEvent
from app.core.logging import get_logger

logger = get_logger(__name__)


async def log_audit_event(
    db: AsyncSession,
    event_type: str,
    user_id: int | None = None,
    entity_type: str | None = None,
    entity_id: int | None = None,
    details: dict | None = None,
    ip_address: str | None = None,
):
    event = AuditEvent(
        user_id=user_id,
        event_type=event_type,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=ip_address,
    )
    db.add(event)
    await db.flush()
    logger.info(
        "audit_event",
        event_type=event_type,
        user_id=user_id,
        entity_type=entity_type,
        entity_id=entity_id,
    )
    return event
