from sqlalchemy import Column, Integer, String, Boolean, Date, ForeignKey, Enum, Text, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.database import Base
import enum


class UserRole(str, enum.Enum):
    EMPLOYEE = "employee"
    DEPARTMENT_HEAD = "department_head"
    MANAGEMENT_HEAD = "management_head"
    HR = "hr"
    ADMIN = "admin"


class ApprovalStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class VacationType(str, enum.Enum):
    MAIN = "main"
    ADDITIONAL = "additional"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.EMPLOYEE, nullable=False)
    is_active = Column(Boolean, default=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    department = relationship("Department", back_populates="users")
    vacations = relationship("Vacation", back_populates="employee", cascade="all, delete-orphan")
    approvals_as_approver = relationship("Approval", foreign_keys="Approval.approver_id", back_populates="approver")


class Management(Base):
    __tablename__ = "managements"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    departments = relationship("Department", back_populates="management", cascade="all, delete-orphan")


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    management_id = Column(Integer, ForeignKey("managements.id"), nullable=False)
    head_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    management = relationship("Management", back_populates="departments")
    users = relationship("User", back_populates="department")
    head = relationship("User", foreign_keys=[head_id])


class SubmissionPeriod(Base):
    __tablename__ = "submission_periods"

    id = Column(Integer, primary_key=True, index=True)
    year = Column(Integer, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class VacationSettings(Base):
    __tablename__ = "vacation_settings"

    id = Column(Integer, primary_key=True, index=True)
    main_vacation_days = Column(Integer, default=28, nullable=False)
    additional_vacation_days = Column(Integer, default=3, nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)


class Vacation(Base):
    __tablename__ = "vacations"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    year = Column(Integer, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    vacation_type = Column(Enum(VacationType), nullable=False)
    days_count = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    employee = relationship("User", back_populates="vacations")
    approvals = relationship("Approval", back_populates="vacation", cascade="all, delete-orphan", order_by="Approval.level")


class Approval(Base):
    __tablename__ = "approvals"

    id = Column(Integer, primary_key=True, index=True)
    vacation_id = Column(Integer, ForeignKey("vacations.id"), nullable=False)
    approver_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    level = Column(Integer, nullable=False)  # 1 - department head, 2 - management head, 3 - hr
    status = Column(Enum(ApprovalStatus), default=ApprovalStatus.PENDING, nullable=False)
    comment = Column(Text, nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    vacation = relationship("Vacation", back_populates="approvals")
    approver = relationship("User", foreign_keys=[approver_id])
