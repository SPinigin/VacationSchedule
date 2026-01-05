from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from typing import List
from datetime import datetime
from backend.database import get_db
from backend.models import (
    Approval, Vacation, User, Department, ApprovalStatus, UserRole
)
from backend.schemas import ApprovalResponse, ApprovalCreate, ApprovalUpdate, ApprovalWithVacation
from backend.dependencies import get_current_active_user, require_role

router = APIRouter()


def get_approval_level(user: User, vacation: Vacation, db: Session) -> int:
    """Определить уровень согласования для пользователя"""
    employee = vacation.employee
    
    # Уровень 1: Начальник отдела
    if user.role == UserRole.DEPARTMENT_HEAD:
        if employee.department_id and employee.department_id == user.department_id:
            return 1
    
    # Уровень 2: Начальник управления
    if user.role == UserRole.MANAGEMENT_HEAD:
        if employee.department:
            management = employee.department.management
            # Проверяем, является ли пользователь начальником этого управления
            # (упрощенная логика, нужно доработать на основе реальной структуры)
            return 2
    
    # Уровень 3: HR
    if user.role == UserRole.HR:
        return 3
    
    return 0


@router.get("/pending", response_model=List[ApprovalWithVacation])
async def get_pending_approvals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Получить список отпусков, ожидающих согласования"""
    pending_approvals = []
    
    if current_user.role == UserRole.DEPARTMENT_HEAD:
        # Получаем отпуска сотрудников отдела
        dept_users = db.query(User.id).filter(User.department_id == current_user.department_id).all()
        user_ids = [u.id for u in dept_users]
        vacations = db.query(Vacation).filter(Vacation.employee_id.in_(user_ids)).all()
        
        for vacation in vacations:
            # Проверяем, есть ли уже согласование на уровне 1
            existing = db.query(Approval).filter(
                and_(
                    Approval.vacation_id == vacation.id,
                    Approval.level == 1
                )
            ).first()
            if not existing:
                # Создаем запись на согласование
                approval = Approval(
                    vacation_id=vacation.id,
                    approver_id=current_user.id,
                    level=1,
                    status=ApprovalStatus.PENDING
                )
                db.add(approval)
                pending_approvals.append(approval)
        
        db.commit()
    
    elif current_user.role == UserRole.MANAGEMENT_HEAD:
        # Получаем все отделы управления, где пользователь является начальником
        # Находим управление, где пользователь является начальником
        # (упрощенная логика - в реальной системе нужно связать пользователя с управлением)
        # Получаем все отпуска, которые прошли согласование на уровне 1
        level1_approvals = db.query(Approval).filter(
            and_(
                Approval.level == 1,
                Approval.status == ApprovalStatus.APPROVED
            )
        ).all()
        
        # Фильтруем отпуска по управлениям (через отделы)
        for approval in level1_approvals:
            vacation = db.query(Vacation).filter(Vacation.id == approval.vacation_id).first()
            if vacation and vacation.employee.department:
                # Проверяем, есть ли уже согласование на уровне 2
                existing = db.query(Approval).filter(
                    and_(
                        Approval.vacation_id == approval.vacation_id,
                        Approval.level == 2
                    )
                ).first()
                if not existing:
                    # Создаем запись на согласование для начальника управления
                    approval2 = Approval(
                        vacation_id=approval.vacation_id,
                        approver_id=current_user.id,
                        level=2,
                        status=ApprovalStatus.PENDING
                    )
                    db.add(approval2)
                    pending_approvals.append(approval2)
        
        db.commit()
    
    elif current_user.role == UserRole.HR:
        # Получаем все отпуска, которые прошли согласование на уровне 2
        level2_approvals = db.query(Approval).filter(
            and_(
                Approval.level == 2,
                Approval.status == ApprovalStatus.APPROVED
            )
        ).all()
        
        for approval in level2_approvals:
            # Проверяем, есть ли уже согласование на уровне 3
            existing = db.query(Approval).filter(
                and_(
                    Approval.vacation_id == approval.vacation_id,
                    Approval.level == 3
                )
            ).first()
            if not existing:
                approval = Approval(
                    vacation_id=approval.vacation_id,
                    approver_id=current_user.id,
                    level=3,
                    status=ApprovalStatus.PENDING
                )
                db.add(approval)
                pending_approvals.append(approval)
        
        db.commit()
    
    # Получаем все pending approvals для текущего пользователя
    approvals = db.query(Approval).filter(
        and_(
            Approval.approver_id == current_user.id,
            Approval.status == ApprovalStatus.PENDING
        )
    ).all()
    
    return approvals


@router.post("/{vacation_id}/approve", response_model=ApprovalResponse)
async def approve_vacation(
    vacation_id: int,
    approval_update: ApprovalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Согласовать или отклонить отпуск"""
    vacation = db.query(Vacation).filter(Vacation.id == vacation_id).first()
    if not vacation:
        raise HTTPException(status_code=404, detail="Vacation not found")
    
    # Определяем уровень согласования
    level = get_approval_level(current_user, vacation, db)
    if level == 0:
        raise HTTPException(status_code=403, detail="You don't have permission to approve this vacation")
    
    # Находим или создаем запись согласования
    approval = db.query(Approval).filter(
        and_(
            Approval.vacation_id == vacation_id,
            Approval.level == level,
            Approval.approver_id == current_user.id
        )
    ).first()
    
    if not approval:
        approval = Approval(
            vacation_id=vacation_id,
            approver_id=current_user.id,
            level=level,
            status=approval_update.status
        )
        db.add(approval)
    else:
        approval.status = approval_update.status
        if approval_update.comment:
            approval.comment = approval_update.comment
    
    if approval_update.status == ApprovalStatus.APPROVED:
        approval.approved_at = datetime.utcnow()
        
        # Если это согласование на уровне 1, проверяем все отпуска отдела
        if level == 1:
            # Проверяем, все ли отпуска отдела согласованы
            dept_users = db.query(User.id).filter(User.department_id == current_user.department_id).all()
            user_ids = [u.id for u in dept_users]
            dept_vacations = db.query(Vacation).filter(Vacation.employee_id.in_(user_ids)).all()
            
            all_approved = True
            for v in dept_vacations:
                level1_approval = db.query(Approval).filter(
                    and_(
                        Approval.vacation_id == v.id,
                        Approval.level == 1
                    )
                ).first()
                if not level1_approval or level1_approval.status != ApprovalStatus.APPROVED:
                    all_approved = False
                    break
            
            # Если все отпуска отдела согласованы, создаем запись на уровень 2
            if all_approved:
                # Находим управление отдела
                dept = db.query(Department).filter(Department.id == current_user.department_id).first()
                if dept:
                    # Находим начальника управления
                    # (упрощенная логика - в реальной системе нужно связать пользователя с управлением)
                    management_head = db.query(User).filter(
                        User.role == UserRole.MANAGEMENT_HEAD
                    ).first()
                    
                    if management_head:
                        for v in dept_vacations:
                            existing = db.query(Approval).filter(
                                and_(
                                    Approval.vacation_id == v.id,
                                    Approval.level == 2
                                )
                            ).first()
                            if not existing:
                                approval2 = Approval(
                                    vacation_id=v.id,
                                    approver_id=management_head.id,
                                    level=2,
                                    status=ApprovalStatus.PENDING
                                )
                                db.add(approval2)
        
        # Если это согласование на уровне 2, проверяем все отпуска управления
        elif level == 2:
            # Получаем управление через отдел сотрудника
            employee = vacation.employee
            if employee.department:
                management = employee.department.management
                # Получаем все отделы управления
                depts = db.query(Department.id).filter(Department.management_id == management.id).all()
                dept_ids = [d.id for d in depts]
                # Получаем всех сотрудников этих отделов
                mgmt_users = db.query(User.id).filter(User.department_id.in_(dept_ids)).all()
                user_ids = [u.id for u in mgmt_users]
                # Получаем все отпуска управления
                mgmt_vacations = db.query(Vacation).filter(Vacation.employee_id.in_(user_ids)).all()
                
                all_approved = True
                for v in mgmt_vacations:
                    level2_approval = db.query(Approval).filter(
                        and_(
                            Approval.vacation_id == v.id,
                            Approval.level == 2
                        )
                    ).first()
                    if not level2_approval or level2_approval.status != ApprovalStatus.APPROVED:
                        all_approved = False
                        break
                
                # Если все отпуска управления согласованы, создаем запись на уровень 3 (HR)
                if all_approved:
                    hr_user = db.query(User).filter(User.role == UserRole.HR).first()
                    if hr_user:
                        for v in mgmt_vacations:
                            existing = db.query(Approval).filter(
                                and_(
                                    Approval.vacation_id == v.id,
                                    Approval.level == 3
                                )
                            ).first()
                            if not existing:
                                approval3 = Approval(
                                    vacation_id=v.id,
                                    approver_id=hr_user.id,
                                    level=3,
                                    status=ApprovalStatus.PENDING
                                )
                                db.add(approval3)
    
    elif approval_update.status == ApprovalStatus.REJECTED:
        # При отклонении уведомляем сотрудника
        pass
    
    db.commit()
    db.refresh(approval)
    return approval


@router.get("/{vacation_id}", response_model=List[ApprovalResponse])
async def get_vacation_approvals(
    vacation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Получить историю согласований отпуска"""
    vacation = db.query(Vacation).filter(Vacation.id == vacation_id).first()
    if not vacation:
        raise HTTPException(status_code=404, detail="Vacation not found")
    
    # Сотрудник может видеть согласования своего отпуска
    if vacation.employee_id != current_user.id and current_user.role not in [UserRole.ADMIN, UserRole.HR]:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    approvals = db.query(Approval).filter(Approval.vacation_id == vacation_id).order_by(Approval.level).all()
    return approvals
