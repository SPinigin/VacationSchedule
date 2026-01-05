"""
Скрипт для инициализации тестовых данных
"""
from sqlalchemy.orm import Session
from backend.database import SessionLocal, Base, engine
from backend.models import (
    User, Management, Department, VacationSettings, SubmissionPeriod, UserRole
)
from backend.utils import get_password_hash
from datetime import date

# Создаем таблицы
Base.metadata.create_all(bind=engine)

db = SessionLocal()


def init_test_data():
    """Инициализация тестовых данных"""
    
    # Создаем настройки отпусков
    settings = db.query(VacationSettings).first()
    if not settings:
        settings = VacationSettings(main_vacation_days=28, additional_vacation_days=3)
        db.add(settings)
        db.commit()
    
    # Создаем управления
    managements_data = [
        {"name": "Управление по добыче"},
        {"name": "Управление по транспортировке"},
        {"name": "Управление по переработке"},
    ]
    
    for mgmt_data in managements_data:
        existing = db.query(Management).filter(Management.name == mgmt_data["name"]).first()
        if not existing:
            management = Management(**mgmt_data)
            db.add(management)
    
    db.commit()
    
    # Получаем управления для создания отделов
    mgmt_dobycha = db.query(Management).filter(Management.name == "Управление по добыче").first()
    mgmt_transport = db.query(Management).filter(Management.name == "Управление по транспортировке").first()
    mgmt_pererabotka = db.query(Management).filter(Management.name == "Управление по переработке").first()
    
    # Создаем отделы
    departments_data = [
        {"name": "Отдел бурения", "management_id": mgmt_dobycha.id},
        {"name": "Отдел эксплуатации", "management_id": mgmt_dobycha.id},
        {"name": "Отдел логистики", "management_id": mgmt_transport.id},
        {"name": "Отдел трубопроводов", "management_id": mgmt_transport.id},
        {"name": "Отдел очистки", "management_id": mgmt_pererabotka.id},
        {"name": "Отдел качества", "management_id": mgmt_pererabotka.id},
    ]
    
    for dept_data in departments_data:
        existing = db.query(Department).filter(
            Department.name == dept_data["name"],
            Department.management_id == dept_data["management_id"]
        ).first()
        if not existing:
            department = Department(**dept_data)
            db.add(department)
    
    db.commit()
    
    # Получаем отделы
    dept_burenie = db.query(Department).filter(Department.name == "Отдел бурения").first()
    dept_expluat = db.query(Department).filter(Department.name == "Отдел эксплуатации").first()
    dept_logistika = db.query(Department).filter(Department.name == "Отдел логистики").first()
    dept_truboprovod = db.query(Department).filter(Department.name == "Отдел трубопроводов").first()
    dept_ochistka = db.query(Department).filter(Department.name == "Отдел очистки").first()
    dept_kachestvo = db.query(Department).filter(Department.name == "Отдел качества").first()
    
    # Создаем пользователей
    users_data = [
        # Администратор
        {
            "email": "admin@company.com",
            "full_name": "Администратор Системы",
            "password": "admin123",
            "role": UserRole.ADMIN,
            "department_id": None
        },
        # HR
        {
            "email": "hr@company.com",
            "full_name": "Сотрудник Кадровой Службы",
            "password": "hr123",
            "role": UserRole.HR,
            "department_id": None
        },
        # Начальники управлений
        {
            "email": "head.dobycha@company.com",
            "full_name": "Иванов Иван Иванович",
            "password": "head123",
            "role": UserRole.MANAGEMENT_HEAD,
            "department_id": None
        },
        {
            "email": "head.transport@company.com",
            "full_name": "Петров Петр Петрович",
            "password": "head123",
            "role": UserRole.MANAGEMENT_HEAD,
            "department_id": None
        },
        {
            "email": "head.pererabotka@company.com",
            "full_name": "Сидоров Сидор Сидорович",
            "password": "head123",
            "role": UserRole.MANAGEMENT_HEAD,
            "department_id": None
        },
        # Начальники отделов
        {
            "email": "head.burenie@company.com",
            "full_name": "Смирнов Алексей Владимирович",
            "password": "dept123",
            "role": UserRole.DEPARTMENT_HEAD,
            "department_id": dept_burenie.id
        },
        {
            "email": "head.expluat@company.com",
            "full_name": "Козлов Дмитрий Сергеевич",
            "password": "dept123",
            "role": UserRole.DEPARTMENT_HEAD,
            "department_id": dept_expluat.id
        },
        {
            "email": "head.logistika@company.com",
            "full_name": "Новиков Андрей Николаевич",
            "password": "dept123",
            "role": UserRole.DEPARTMENT_HEAD,
            "department_id": dept_logistika.id
        },
        {
            "email": "head.truboprovod@company.com",
            "full_name": "Морозов Сергей Александрович",
            "password": "dept123",
            "role": UserRole.DEPARTMENT_HEAD,
            "department_id": dept_truboprovod.id
        },
        {
            "email": "head.ochistka@company.com",
            "full_name": "Волков Павел Игоревич",
            "password": "dept123",
            "role": UserRole.DEPARTMENT_HEAD,
            "department_id": dept_ochistka.id
        },
        {
            "email": "head.kachestvo@company.com",
            "full_name": "Соколов Игорь Викторович",
            "password": "dept123",
            "role": UserRole.DEPARTMENT_HEAD,
            "department_id": dept_kachestvo.id
        },
        # Сотрудники
        {
            "email": "employee1@company.com",
            "full_name": "Федоров Федор Федорович",
            "password": "emp123",
            "role": UserRole.EMPLOYEE,
            "department_id": dept_burenie.id
        },
        {
            "email": "employee2@company.com",
            "full_name": "Николаев Николай Николаевич",
            "password": "emp123",
            "role": UserRole.EMPLOYEE,
            "department_id": dept_burenie.id
        },
        {
            "email": "employee3@company.com",
            "full_name": "Орлов Олег Олегович",
            "password": "emp123",
            "role": UserRole.EMPLOYEE,
            "department_id": dept_expluat.id
        },
        {
            "email": "employee4@company.com",
            "full_name": "Лебедев Леонид Леонидович",
            "password": "emp123",
            "role": UserRole.EMPLOYEE,
            "department_id": dept_expluat.id
        },
        {
            "email": "employee5@company.com",
            "full_name": "Соловьев Семен Семенович",
            "password": "emp123",
            "role": UserRole.EMPLOYEE,
            "department_id": dept_logistika.id
        },
        {
            "email": "employee6@company.com",
            "full_name": "Васильев Василий Васильевич",
            "password": "emp123",
            "role": UserRole.EMPLOYEE,
            "department_id": dept_truboprovod.id
        },
        {
            "email": "employee7@company.com",
            "full_name": "Зайцев Захар Захарович",
            "password": "emp123",
            "role": UserRole.EMPLOYEE,
            "department_id": dept_ochistka.id
        },
        {
            "email": "employee8@company.com",
            "full_name": "Павлов Павел Павлович",
            "password": "emp123",
            "role": UserRole.EMPLOYEE,
            "department_id": dept_kachestvo.id
        },
    ]
    
    for user_data in users_data:
        existing = db.query(User).filter(User.email == user_data["email"]).first()
        if not existing:
            password = user_data.pop("password")
            user = User(
                **user_data,
                hashed_password=get_password_hash(password)
            )
            db.add(user)
    
    db.commit()
    
    # Создаем период подачи заявок на следующий год
    next_year = date.today().year + 1
    existing_period = db.query(SubmissionPeriod).filter(SubmissionPeriod.year == next_year).first()
    if not existing_period:
        # Период с 1 ноября текущего года по 31 декабря
        period = SubmissionPeriod(
            year=next_year,
            start_date=date(date.today().year, 11, 1),
            end_date=date(date.today().year, 12, 31),
            is_active=True
        )
        db.add(period)
        db.commit()
    
    print("Тестовые данные успешно созданы!")
    print("\nТестовые пользователи:")
    print("Администратор: admin@company.com / admin123")
    print("HR: hr@company.com / hr123")
    print("Начальник отдела: head.burenie@company.com / dept123")
    print("Сотрудник: employee1@company.com / emp123")


if __name__ == "__main__":
    init_test_data()
    db.close()
