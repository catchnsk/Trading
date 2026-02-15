from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.audit import AuditEvent
from app.schemas.schemas import AuditEventResponse

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=list[AuditEventResponse])
async def list_audit_events(
    event_type: str | None = None,
    limit: int = Query(default=100, le=500),
    offset: int = 0,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(AuditEvent).order_by(AuditEvent.created_at.desc())

    # Non-admin users only see their own events
    if user.role != "admin":
        query = query.where(AuditEvent.user_id == user.id)

    if event_type:
        query = query.where(AuditEvent.event_type == event_type)

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()
