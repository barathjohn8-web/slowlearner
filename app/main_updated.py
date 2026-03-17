from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.routers.agent_routes_updated import router
from app.config import settings
from app.db.init_db import init_db

app = FastAPI(title="AI Education Assessment System")

# Initialize DB on startup
@app.on_event("startup")
def startup():
    init_db()

app.include_router(router, prefix="/api")

app.mount("/static", StaticFiles(directory="./static"), name="static")


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
