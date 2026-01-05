from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from backend.database import get_db
from backend.models import SubmissionPeriod, VacationSettings, User
from backend.schemas import (
    SubmissionPeriodResponse, SubmissionPeriodCreate,
    VacationSettingsResponse, VacationSettingsUpdate
)
from backend.dependencies import require_role
from backend.models import UserRole

router = APIRouter()


@router.get("/submission-periods", response_model=List[SubmissionPeriodResponse])
async def get_submission_periods(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN]))
):
    periods = db.query(SubmissionPeriod).all()
    return periods


@router.post("/submission-periods", response_model=SubmissionPeriodResponse)
async def create_submission_period(
    period: SubmissionPeriodCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN]))
):
    # Деактивируем старые периоды для этого года
    db.query(SubmissionPeriod).filter(
        SubmissionPeriod.year == period.year
    ).update({"is_active": False})
    
    db_period = SubmissionPeriod(**period.dict())
    db.add(db_period)
    db.commit()
    db.refresh(db_period)
    return db_period


@router.put("/submission-periods/{period_id}", response_model=SubmissionPeriodResponse)
async def update_submission_period(
    period_id: int,
    period: SubmissionPeriodCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN]))
):
    db_period = db.query(SubmissionPeriod).filter(SubmissionPeriod.id == period_id).first()
    if not db_period:
        raise HTTPException(status_code=404, detail="Period not found")
    
    update_data = period.dict()
    for field, value in update_data.items():
        setattr(db_period, field, value)
    
    db.commit()
    db.refresh(db_period)
    return db_period


@router.get("/vacation-settings", response_model=VacationSettingsResponse)
async def get_vacation_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.HR]))
):
    settings = db.query(VacationSettings).first()
    if not settings:
        settings = VacationSettings()
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


@router.put("/vacation-settings", response_model=VacationSettingsResponse)
async def update_vacation_settings(
    settings_update: VacationSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN]))
):
    settings = db.query(VacationSettings).first()
    if not settings:
        settings = VacationSettings()
        db.add(settings)
    
    settings.main_vacation_days = settings_update.main_vacation_days
    settings.additional_vacation_days = settings_update.additional_vacation_days
    settings.updated_by = current_user.id
    
    db.commit()
    db.refresh(settings)
    return settings
