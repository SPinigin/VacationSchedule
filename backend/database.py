from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv

load_dotenv()

# Используем SQLite для разработки, если DATABASE_URL не указан
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    # SQLite для локальной разработки
    DATABASE_URL = "sqlite:///./vacation_schedule.db"

# Для SQLite нужен специальный параметр check_same_thread
connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
