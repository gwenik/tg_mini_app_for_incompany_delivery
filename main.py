"""FastAPI application - Mini App server and Admin panel."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import config
from database.db import init_db
from api.routes import api_router, admin_router

BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize app on startup."""
    await init_db()
    yield


app = FastAPI(
    title="SATIYSAR Food Order",
    description="Мини-приложение для заказа еды в компании SATIYSAR",
    lifespan=lifespan,
)

app.include_router(api_router)
app.include_router(admin_router)

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Serve Mini App - main entry point."""
    return templates.TemplateResponse(
        "app.html",
        {
            "request": request,
            "api_url": config.APP_URL,
        },
    )


@app.get("/admin", response_class=HTMLResponse)
async def admin(request: Request):
    """Serve Admin panel."""
    return templates.TemplateResponse(
        "admin.html",
        {
            "request": request,
            "api_url": config.APP_URL,
        },
    )


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}
