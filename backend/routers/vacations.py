from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from typing import List
from datetime import date, datetime
from backend.database import get_db
from backend.models import (
    Vacation, User, SubmissionPeriod, VacationSettings,
    Approval, ApprovalStatus, VacationType, Department
)
from backend.schemas import (
    VacationResponse, VacationCreate, VacationUpdate,
    VacationWithEmployee, VacationCalendarItem
)
from backend.dependencies import get_current_active_user, require_role
from backend.models import UserRole
from backend.utils import validate_vacation_dates, calculate_working_days

router = APIRouter()


def check_submission_period(db: Session, year: int) -> bool:
    """Проверка, можно ли сейчас подавать заявки на отпуск"""
    period = db.query(SubmissionPeriod).filter(
        and_(
            SubmissionPeriod.year == year,
            SubmissionPeriod.is_active == True
        )
    ).first()
    if not period:
        return False
    today = date.today()
    return period.start_date <= today <= period.end_date


def get_vacation_status(vacation: Vacation, db: Session) -> str:
    """Получить статус согласования отпуска"""
    approvals = db.query(Approval).filter(Approval.vacation_id == vacation.id).order_by(Approval.level).all()
    if not approvals:
        return "not_submitted"
    for approval in approvals:
        if approval.status == ApprovalStatus.REJECTED:
            return "rejected"
        if approval.status == ApprovalStatus.PENDING:
            return "pending"
    return "approved"


@router.get("/", response_model=List[VacationResponse])
async def get_vacations(
    year: int = None,
    employee_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    query = db.query(Vacation)
    
    # Обычный сотрудник видит только свои отпуска
    if current_user.role == UserRole.EMPLOYEE:
        query = query.filter(Vacation.employee_id == current_user.id)
    # Начальник отдела видит отпуска своих сотрудников
    elif current_user.role == UserRole.DEPARTMENT_HEAD and current_user.department_id:
        dept_users = db.query(User.id).filter(User.department_id == current_user.department_id).all()
        user_ids = [u.id for u in dept_users]
        query = query.filter(Vacation.employee_id.in_(user_ids))
    # Начальник управления видит отпуска всех отделов своего управления
    elif current_user.role == UserRole.MANAGEMENT_HEAD:
        # Получаем все отделы управления, где пользователь является начальником
        dept = db.query(User.department_id).filter(User.id == current_user.id).first()
        if dept and dept.department_id:
            management_id = db.query(User.department).filter(User.id == current_user.id).first()
            # Упрощенная логика - нужно будет доработать
            pass
    
    if year:
        query = query.filter(Vacation.year == year)
    if employee_id:
        query = query.filter(Vacation.employee_id == employee_id)
    
    vacations = query.all()
    return vacations


@router.get("/calendar", response_model=List[VacationCalendarItem])
async def get_vacation_calendar(
    year: int,
    management_id: int = None,
    department_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Получить календарь отпусков для отображения"""
    from sqlalchemy.orm import joinedload
    
    query = db.query(Vacation).filter(Vacation.year == year)
    
    if department_id:
        users = db.query(User.id).filter(User.department_id == department_id).all()
        user_ids = [u.id for u in users]
        query = query.filter(Vacation.employee_id.in_(user_ids))
    elif management_id:
        # Получаем все отделы управления
        depts = db.query(Department.id).filter(Department.management_id == management_id).all()
        dept_ids = [d.id for d in depts]
        users = db.query(User.id).filter(User.department_id.in_(dept_ids)).all()
        user_ids = [u.id for u in users]
        query = query.filter(Vacation.employee_id.in_(user_ids))
    
    vacations = query.options(joinedload(Vacation.employee)).all()
    
    result = []
    for vacation in vacations:
        employee = vacation.employee
        dept = employee.department
        management = dept.management if dept else None
        
        status = get_vacation_status(vacation, db)
        
        result.append(VacationCalendarItem(
            id=vacation.id,
            employee_id=employee.id,
            employee_name=employee.full_name,
            department_id=dept.id if dept else None,
            department_name=dept.name if dept else None,
            management_id=management.id if management else None,
            management_name=management.name if management else None,
            start_date=vacation.start_date,
            end_date=vacation.end_date,
            vacation_type=vacation.vacation_type,
            days_count=vacation.days_count,
            status=status
        ))
    
    return result


@router.post("/", response_model=VacationResponse)
async def create_vacation(
    vacation: VacationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # Проверка периода подачи заявок
    if not check_submission_period(db, vacation.year):
        raise HTTPException(
            status_code=400,
            detail="Период подачи заявок на отпуск закрыт или не установлен"
        )
    
    # Получаем настройки отпусков
    settings = db.query(VacationSettings).first()
    if not settings:
        settings = VacationSettings()
        db.add(settings)
        db.commit()
        db.refresh(settings)
    
    # Валидация дат
    is_valid, error_msg = validate_vacation_dates(
        vacation.start_date,
        vacation.end_date,
        vacation.vacation_type,
        vacation.days_count,
        settings.main_vacation_days,
        settings.additional_vacation_days
    )
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # Проверка, что сотрудник не превышает лимит дней
    if vacation.vacation_type == VacationType.MAIN:
        existing_main = db.query(Vacation).filter(
            and_(
                Vacation.employee_id == current_user.id,
                Vacation.year == vacation.year,
                Vacation.vacation_type == VacationType.MAIN
            )
        ).all()
        total_days = sum(v.days_count for v in existing_main) + vacation.days_count
        if total_days > settings.main_vacation_days:
            raise HTTPException(
                status_code=400,
                detail=f"Превышен лимит основного отпуска. Доступно: {settings.main_vacation_days - sum(v.days_count for v in existing_main)} дней"
            )
    elif vacation.vacation_type == VacationType.ADDITIONAL:
        existing_additional = db.query(Vacation).filter(
            and_(
                Vacation.employee_id == current_user.id,
                Vacation.year == vacation.year,
                Vacation.vacation_type == VacationType.ADDITIONAL
            )
        ).all()
        total_days = sum(v.days_count for v in existing_additional) + vacation.days_count
        if total_days > settings.additional_vacation_days:
            raise HTTPException(
                status_code=400,
                detail=f"Превышен лимит дополнительного отпуска. Доступно: {settings.additional_vacation_days - sum(v.days_count for v in existing_additional)} дней"
            )
    
    # Создаем отпуск
    db_vacation = Vacation(
        employee_id=current_user.id,
        year=vacation.year,
        start_date=vacation.start_date,
        end_date=vacation.end_date,
        vacation_type=vacation.vacation_type,
        days_count=vacation.days_count
    )
    db.add(db_vacation)
    db.commit()
    db.refresh(db_vacation)
    
    return db_vacation


@router.put("/{vacation_id}", response_model=VacationResponse)
async def update_vacation(
    vacation_id: int,
    vacation_update: VacationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    db_vacation = db.query(Vacation).filter(Vacation.id == vacation_id).first()
    if not db_vacation:
        raise HTTPException(status_code=404, detail="Vacation not found")
    
    # Проверка прав доступа
    if db_vacation.employee_id != current_user.id and current_user.role not in [UserRole.ADMIN]:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    # Проверка периода подачи заявок
    if not check_submission_period(db, db_vacation.year):
        raise HTTPException(
            status_code=400,
            detail="Период подачи заявок на отпуск закрыт, изменения невозможны"
        )
    
    # Проверка, что отпуск еще не согласован
    approvals = db.query(Approval).filter(Approval.vacation_id == vacation_id).all()
    if any(a.status == ApprovalStatus.APPROVED for a in approvals):
        raise HTTPException(
            status_code=400,
            detail="Нельзя изменить уже согласованный отпуск"
        )
    
    update_data = vacation_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_vacation, field, value)
    
    db.commit()
    db.refresh(db_vacation)
    return db_vacation


@router.post("/{vacation_id}/submit", response_model=VacationResponse)
async def submit_vacation(
    vacation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Отправить отпуск на согласование"""
    db_vacation = db.query(Vacation).filter(Vacation.id == vacation_id).first()
    if not db_vacation:
        raise HTTPException(status_code=404, detail="Vacation not found")
    
    if db_vacation.employee_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    # Проверяем, что отпуск еще не отправлен
    existing = db.query(Approval).filter(Approval.vacation_id == vacation_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Vacation already submitted")
    
    # Создаем запись на согласование у начальника отдела
    employee = db_vacation.employee
    if not employee.department_id:
        raise HTTPException(status_code=400, detail="Employee has no department")
    
    dept = db.query(Department).filter(Department.id == employee.department_id).first()
    if not dept or not dept.head_id:
        raise HTTPException(status_code=400, detail="Department has no head")
    
    approval = Approval(
        vacation_id=vacation_id,
        approver_id=dept.head_id,
        level=1,
        status=ApprovalStatus.PENDING
    )
    db.add(approval)
    db.commit()
    db.refresh(db_vacation)
    
    return db_vacation


@router.delete("/{vacation_id}")
async def delete_vacation(
    vacation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    db_vacation = db.query(Vacation).filter(Vacation.id == vacation_id).first()
    if not db_vacation:
        raise HTTPException(status_code=404, detail="Vacation not found")
    
    if db_vacation.employee_id != current_user.id and current_user.role not in [UserRole.ADMIN]:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    if not check_submission_period(db, db_vacation.year):
        raise HTTPException(
            status_code=400,
            detail="Период подачи заявок на отпуск закрыт, удаление невозможно"
        )
    
    db.delete(db_vacation)
    db.commit()
    return {"message": "Vacation deleted"}
