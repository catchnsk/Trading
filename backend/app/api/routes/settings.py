from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.models.user import User
from app.models.settings import RiskSettings
from app.schemas.schemas import RiskSettingsUpdate, RiskSettingsResponse
from app.services.audit import log_audit_event

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/risk", response_model=RiskSettingsResponse)
async def get_risk_settings(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(RiskSettings).limit(1))
    settings = result.scalar_one_or_none()
    if not settings:
        settings = RiskSettings()
        db.add(settings)
        await db.flush()
    return settings


@router.put("/risk", response_model=RiskSettingsResponse)
async def update_risk_settings(
    data: RiskSettingsUpdate,
    user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(RiskSettings).limit(1))
    settings = result.scalar_one_or_none()
    if not settings:
        settings = RiskSettings()
        db.add(settings)
        await db.flush()

    changes = {}
    for field, value in data.model_dump(exclude_unset=True).items():
        old_value = getattr(settings, field)
        if old_value != value:
            changes[field] = {"old": old_value, "new": value}
            setattr(settings, field, value)

    if changes:
        await log_audit_event(
            db, "settings_changed", user_id=user.id,
            entity_type="risk_settings",
            details=changes,
        )

    await db.flush()
    return settings
