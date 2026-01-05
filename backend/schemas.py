from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import date, datetime
from backend.models import UserRole, ApprovalStatus, VacationType


# User schemas
class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: UserRole = UserRole.EMPLOYEE


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role: Optional[UserRole] = None
    department_id: Optional[int] = None
    is_active: Optional[bool] = None


class UserResponse(UserBase):
    id: int
    department_id: Optional[int] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# Auth schemas
class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None


# Management schemas
class ManagementBase(BaseModel):
    name: str


class ManagementCreate(ManagementBase):
    pass


class ManagementResponse(ManagementBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Department schemas
class DepartmentBase(BaseModel):
    name: str
    management_id: int
    head_id: Optional[int] = None


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentResponse(DepartmentBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class DepartmentWithManagement(DepartmentResponse):
    management: ManagementResponse


# Submission Period schemas
class SubmissionPeriodBase(BaseModel):
    year: int
    start_date: date
    end_date: date
    is_active: bool = True


class SubmissionPeriodCreate(SubmissionPeriodBase):
    pass


class SubmissionPeriodResponse(SubmissionPeriodBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Vacation Settings schemas
class VacationSettingsBase(BaseModel):
    main_vacation_days: int = 28
    additional_vacation_days: int = 3


class VacationSettingsUpdate(VacationSettingsBase):
    pass


class VacationSettingsResponse(VacationSettingsBase):
    id: int
    updated_at: Optional[datetime] = None
    updated_by: Optional[int] = None

    class Config:
        from_attributes = True


# Vacation schemas
class VacationBase(BaseModel):
    start_date: date
    end_date: date
    vacation_type: VacationType
    days_count: int


class VacationCreate(VacationBase):
    year: int


class VacationUpdate(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    days_count: Optional[int] = None


class VacationResponse(VacationBase):
    id: int
    employee_id: int
    year: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class VacationWithEmployee(VacationResponse):
    employee: UserResponse


# Approval schemas
class ApprovalBase(BaseModel):
    vacation_id: int
    approver_id: int
    level: int
    status: ApprovalStatus = ApprovalStatus.PENDING
    comment: Optional[str] = None


class ApprovalCreate(BaseModel):
    vacation_id: int
    comment: Optional[str] = None


class ApprovalUpdate(BaseModel):
    status: ApprovalStatus
    comment: Optional[str] = None


class ApprovalResponse(ApprovalBase):
    id: int
    approved_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ApprovalWithVacation(ApprovalResponse):
    vacation: VacationResponse


# Dashboard schemas
class VacationCalendarItem(BaseModel):
    id: int
    employee_id: int
    employee_name: str
    department_id: Optional[int]
    department_name: Optional[str]
    management_id: Optional[int]
    management_name: Optional[str]
    start_date: date
    end_date: date
    vacation_type: VacationType
    days_count: int
    status: str  # aggregated approval status
