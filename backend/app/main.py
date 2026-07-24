from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.routers import complaints, copilot, documents

# Create tables on startup (fine for a demo; use Alembic migrations in production)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Pharma Customer Complaint Management API",
    description="AI-powered Customer Complaint Management System for API/FDF pharmaceutical manufacturing QMS",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(complaints.router)
app.include_router(copilot.router)
app.include_router(documents.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
