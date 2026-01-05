from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from backend.database import get_db
from backend.models import Management, Department, User
from backend.schemas import (
    ManagementResponse, ManagementCreate,
    DepartmentResponse, DepartmentCreate, DepartmentWithManagement
)
from backend.dependencies import get_current_active_user, require_role
from backend.models import UserRole

router = APIRouter()


@router.get("/managements", response_model=List[ManagementResponse])
async def get_managements(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    managements = db.query(Management).all()
    return managements


@router.get("/managements/{management_id}", response_model=ManagementResponse)
async def get_management(
    management_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    management = db.query(Management).filter(Management.id == management_id).first()
    if not management:
        raise HTTPException(status_code=404, detail="Management not found")
    return management


@router.post("/managements", response_model=ManagementResponse)
async def create_management(
    management: ManagementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN]))
):
    db_management = db.query(Management).filter(Management.name == management.name).first()
    if db_management:
        raise HTTPException(status_code=400, detail="Management already exists")
    db_management = Management(**management.dict())
    db.add(db_management)
    db.commit()
    db.refresh(db_management)
    return db_management


@router.get("/", response_model=List[DepartmentWithManagement])
async def get_departments(
    management_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    query = db.query(Department)
    if management_id:
        query = query.filter(Department.management_id == management_id)
    departments = query.all()
    return departments


@router.get("/{department_id}", response_model=DepartmentWithManagement)
async def get_department(
    department_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    return department


@router.post("/", response_model=DepartmentResponse)
async def create_department(
    department: DepartmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN]))
):
    # Проверяем существование управления
    management = db.query(Management).filter(Management.id == department.management_id).first()
    if not management:
        raise HTTPException(status_code=404, detail="Management not found")
    db_department = Department(**department.dict())
    db.add(db_department)
    db.commit()
    db.refresh(db_department)
    return db_department
