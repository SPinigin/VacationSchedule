from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Optional
from datetime import date
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter
from io import BytesIO
from backend.database import get_db
from backend.models import Vacation, User, Department, Management, Approval, ApprovalStatus
from backend.dependencies import get_current_active_user, require_role
from backend.models import UserRole

router = APIRouter()


def get_vacation_status_text(vacation: Vacation, db: Session) -> str:
    """Получить текстовый статус отпуска"""
    approvals = db.query(Approval).filter(Approval.vacation_id == vacation.id).order_by(Approval.level).all()
    if not approvals:
        return "Не отправлен"
    
    for approval in approvals:
        if approval.status == ApprovalStatus.REJECTED:
            return "Отклонен"
        if approval.status == ApprovalStatus.PENDING:
            if approval.level == 1:
                return "На согласовании у начальника отдела"
            elif approval.level == 2:
                return "На согласовании у начальника управления"
            elif approval.level == 3:
                return "На согласовании у HR"
    
    return "Согласован"


@router.get("/excel")
async def export_to_excel(
    year: int,
    management_id: Optional[int] = None,
    department_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.HR]))
):
    """Экспорт отпусков в Excel"""
    query = db.query(Vacation).filter(Vacation.year == year)
    
    if department_id:
        users = db.query(User.id).filter(User.department_id == department_id).all()
        user_ids = [u.id for u in users]
        query = query.filter(Vacation.employee_id.in_(user_ids))
    elif management_id:
        depts = db.query(Department.id).filter(Department.management_id == management_id).all()
        dept_ids = [d.id for d in depts]
        users = db.query(User.id).filter(User.department_id.in_(dept_ids)).all()
        user_ids = [u.id for u in users]
        query = query.filter(Vacation.employee_id.in_(user_ids))
    
    vacations = query.all()
    
    # Создаем Excel файл
    wb = Workbook()
    ws = wb.active
    ws.title = "Отпуска"
    
    # Заголовки
    headers = [
        "ФИО сотрудника",
        "Управление",
        "Отдел",
        "Тип отпуска",
        "Дата начала",
        "Дата окончания",
        "Количество дней",
        "Статус"
    ]
    
    # Стили для заголовков
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.value = header
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
    
    # Данные
    for row_num, vacation in enumerate(vacations, 2):
        employee = vacation.employee
        dept = employee.department
        management = dept.management if dept else None
        
        ws.cell(row=row_num, column=1).value = employee.full_name
        ws.cell(row=row_num, column=2).value = management.name if management else ""
        ws.cell(row=row_num, column=3).value = dept.name if dept else ""
        ws.cell(row=row_num, column=4).value = "Основной" if vacation.vacation_type == "main" else "Дополнительный"
        ws.cell(row=row_num, column=5).value = vacation.start_date
        ws.cell(row=row_num, column=6).value = vacation.end_date
        ws.cell(row=row_num, column=7).value = vacation.days_count
        ws.cell(row=row_num, column=8).value = get_vacation_status_text(vacation, db)
    
    # Автоматическая ширина колонок
    for col_num in range(1, len(headers) + 1):
        column_letter = get_column_letter(col_num)
        ws.column_dimensions[column_letter].width = 20
    
    # Сохраняем в BytesIO
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    
    filename = f"vacations_{year}"
    if management_id:
        filename += f"_management_{management_id}"
    if department_id:
        filename += f"_department_{department_id}"
    filename += ".xlsx"
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
