"""
backend.py - Web API til DST Statistik Agent
=============================================

Starter en webserver der:
1. Serverer frontend (static/)
2. Modtager spørgsmål via POST /chat
3. Kalder agent.py og returnerer svar + tool-kald

Kør:
    cd webapp
    uvicorn backend:app --reload

Åbn: http://localhost:8000
"""

import sys
from pathlib import Path

# Tilføj direct/ til path så vi kan importere agent
sys.path.append(str(Path(__file__).parent.parent / "direct"))

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from agent import StatistikAgent

# Opret app
app = FastAPI(title="DST Statistik Agent")

# Server static filer (HTML, CSS, JS)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Opret agent (én gang)
agent = StatistikAgent()


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    svar: str
    iterationer: int
    tool_kald: list


@app.get("/")
def index():
    """Server frontend."""
    return FileResponse("static/index.html")


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """
    Modtag spørgsmål, kør agent, returner svar.
    
    Request body: {"message": "Hvad er befolkningstallet?"}
    Response: {"svar": "...", "iterationer": 3, "tool_kald": [...]}
    """
    resultat = agent.kør(request.message, verbose=False)
    return ChatResponse(
        svar=resultat["svar"],
        iterationer=resultat["iterationer"],
        tool_kald=resultat["tool_kald"]
    )


if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
