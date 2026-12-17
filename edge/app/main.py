"""Auto5G Edge server (contracts/api.md). State is in memory: run ONE worker.
Run from the repo root:  uvicorn edge.app.main:app --host 0.0.0.0 --port 8000"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .routers import commands, dashboard, positions

app = FastAPI(title="Auto5G Edge")
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])  # isolated lab only


@app.get("/health")
async def health():
    return {"status": "ok"}


app.include_router(positions.router)
app.include_router(commands.router)
app.include_router(dashboard.router)

# Static dashboard, mounted LAST so it doesn't shadow the API routes.
DASHBOARD = Path(__file__).resolve().parents[2] / "dashboard"
if DASHBOARD.is_dir():
    app.mount("/", StaticFiles(directory=DASHBOARD, html=True), name="dashboard")
