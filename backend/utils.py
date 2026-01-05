from passlib.context import CryptContext
from jose import jwt
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def calculate_working_days(start_date, end_date):
    """Подсчет рабочих дней (исключая выходные)"""
    from datetime import date, timedelta
    current = start_date
    count = 0
    while current <= end_date:
        # 5 = Saturday, 6 = Sunday
        if current.weekday() < 5:
            count += 1
        current += timedelta(days=1)
    return count


def validate_vacation_dates(start_date, end_date, vacation_type, days_count, main_vacation_days=28, additional_vacation_days=3):
    """
    Валидация дат отпуска согласно правилам:
    - Основной отпуск (28 дней): одна часть >= 14 дней, остальные >= 7 дней
    - Дополнительный отпуск (3 дня): можно разбить по 1 дню
    """
    from datetime import date, timedelta
    
    if start_date > end_date:
        return False, "Дата начала не может быть позже даты окончания"
    
    working_days = calculate_working_days(start_date, end_date)
    
    if working_days != days_count:
        return False, f"Количество дней не совпадает: указано {days_count}, фактически {working_days}"
    
    if vacation_type == "main":
        if days_count > main_vacation_days:
            return False, f"Основной отпуск не может превышать {main_vacation_days} дней"
        # Проверка минимальной длительности будет при создании всех частей
    elif vacation_type == "additional":
        if days_count > additional_vacation_days:
            return False, f"Дополнительный отпуск не может превышать {additional_vacation_days} дней"
    
    return True, None
