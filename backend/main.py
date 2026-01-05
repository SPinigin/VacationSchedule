from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.database import engine, Base
from backend.routers import auth, users, departments, vacations, approvals, admin, export

# Создаем таблицы
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Vacation Schedule API", version="1.0.0")

# CORS middleware для работы с Vue.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # Vue dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем роутеры
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(departments.router, prefix="/api/departments", tags=["departments"])
app.include_router(vacations.router, prefix="/api/vacations", tags=["vacations"])
app.include_router(approvals.router, prefix="/api/approvals", tags=["approvals"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
app.include_router(export.router, prefix="/api/export", tags=["export"])


@app.get("/")
async def root():
    return {"message": "Vacation Schedule API"}


@app.get("/api/health")
async def health():
    return {"status": "ok"}
