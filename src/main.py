"""
main.py - Hovedindgang til DST Statistik Agent
===============================================

Dette er den eneste fil der skal køres.
Den samler backend API og frontend serving i én FastAPI app.

Kør:
    cd src
    uvicorn main:app --reload

Eller:
    python main.py

Åbn: http://localhost:8000
"""

import os
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Import API routes fra backend
from backend import router as api_router

# Opret hovedapp
app = FastAPI(title="DST Statistik Agent")

# Inkluder API routes
app.include_router(api_router)

# Server static filer (HTML, CSS, JS)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def index():
    """Server frontend."""
    return FileResponse("static/index.html")


@app.get("/agents")
def agents():
    """Server frontend på /agents."""
    return FileResponse("static/index.html")


@app.get("/statbank")
def statbank():
    """Server frontend på /statbank."""
    return FileResponse("static/index.html")


@app.get("/agents/statbank")
def agents_statbank():
    """Server frontend på /agents/statbank."""
    return FileResponse("static/index.html")


@app.get("/history")
def history():
    """Server historik-side."""
    return FileResponse("static/history.html")


@app.get("/test3")
def test3():
    """Server frontend på /test3."""
    return FileResponse("static/index.html")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
