from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.routers import agent_routes, teacher_routes, parent_routes, auth_routes
from app.config import settings
from app.db.session import engine
from app.db import models


cors_origins = [o.strip() for o in (settings.CORS_ORIGINS or "").split(",") if o.strip()]
if not cors_origins:
    cors_origins = ["http://127.0.0.1:8000", "http://localhost:8000"]
# Allow requests from local file pages (Origin: null) for local development.
if "null" not in cors_origins:
    cors_origins.append("null")

# Create all database tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Education Assessment System",
    description="AI-powered slow learner detection and assessment system",
    version="1.0.0"
)

# Enable CORS for frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routers
app.include_router(auth_routes.router, prefix="/api")
app.include_router(agent_routes.router, prefix="/api")
app.include_router(teacher_routes.router, prefix="/api")
app.include_router(parent_routes.router, prefix="/api")

# Mount static files
app.mount("/static", StaticFiles(directory="./static"), name="static")


@app.get("/")
def root():
    """Root endpoint with API information."""
    return {
        "name": "AI Education Assessment System",
        "version": "1.0.0",
        "docs": "/docs",
        "student_page": "/static/student.html",
        "teacher_page": "/static/teacher.html",
        "parent_page": "/static/parent.html"
    }


@app.get("/healthz")
def healthz():
    """Health check endpoint."""
    return {"status": "ok", "database": "connected"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
