"""
backend.py - API routes til DST Statistik Agent
================================================

Indeholder alle API endpoints:
- POST /chat - simpel chat
- GET /chat/stream - SSE streaming

Denne fil opretter en APIRouter som inkluderes i main.py.
"""

import json
import queue
import threading
import os

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional

from agent import StatistikAgent
from config import MAX_HISTORY

# Opret router (ikke app)
router = APIRouter()

# Opret agent (én gang)
agent = StatistikAgent()

# Path til history.json
HISTORY_FILE = os.path.join(os.path.dirname(__file__), 'static', 'history.json')

# Session storage for samtalehistorik (in-memory)
# Key: session_id, Value: list of {role, content}
sessions = {}  # dict[str, list]


class ChatRequest(BaseModel):
    message: str


class TokenInfo(BaseModel):
    input: int
    output: int
    total: int


class ChatResponse(BaseModel):
    svar: str
    iterationer: int
    tool_kald: list
    tokens: Optional[TokenInfo] = None


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """
    Modtag spørgsmål, kør agent, returner svar.
    
    Request body: {"message": "Hvad er befolkningstallet?"}
    Response: {"svar": "...", "iterationer": 3, "tool_kald": [...], "tokens": {...}}
    """
    resultat = agent.kør(request.message, verbose=False)
    return ChatResponse(
        svar=resultat["svar"],
        iterationer=resultat["iterationer"],
        tool_kald=resultat["tool_kald"],
        tokens=resultat.get("tokens")
    )


@router.get("/chat/stream")
async def chat_stream(message: str, session_id: str = "default"):
    """
    SSE endpoint - sender tool-kald live mens agenten arbejder.
    
    Events:
    - tool_call: {tool, input} - når et tool kaldes
    - result: {svar, iterationer, tool_kald} - endeligt svar
    - error: {message} - ved fejl
    """
    
    # Hent eller opret session historik
    if session_id not in sessions:
        sessions[session_id] = []
    historik = sessions[session_id]
    
    def generate():
        event_queue = queue.Queue()
        result_holder = {}
        
        def on_tool_call(tool_name, tool_input):
            """Callback der køres for hvert tool-kald"""
            event_queue.put({
                "type": "tool_call",
                "data": {"tool": tool_name, "input": tool_input}
            })
        
        def run_agent():
            """Kør agent i separat tråd"""
            try:
                result = agent.kør(message, verbose=False, on_tool_call=on_tool_call, historik=historik)
                result_holder["result"] = result
                
                # Gem i historik (user + assistant)
                historik.append({"role": "user", "content": message})
                historik.append({"role": "assistant", "content": result["svar"]})
                
                # Behold kun de seneste MAX_HISTORY udvekslinger (2 beskeder per udveksling)
                while len(historik) > MAX_HISTORY * 2:
                    historik.pop(0)
                
                event_queue.put({"type": "done"})
            except Exception as e:
                event_queue.put({"type": "error", "data": {"message": str(e)}})
        
        # Start agent i baggrunden
        thread = threading.Thread(target=run_agent)
        thread.start()
        
        # Stream events til klienten
        while True:
            try:
                event = event_queue.get(timeout=60)  # 60 sek timeout
                
                if event["type"] == "tool_call":
                    yield f"event: tool_call\ndata: {json.dumps(event['data'], ensure_ascii=False)}\n\n"
                
                elif event["type"] == "done":
                    result = result_holder.get("result", {})
                    yield f"event: result\ndata: {json.dumps(result, ensure_ascii=False)}\n\n"
                    break
                
                elif event["type"] == "error":
                    yield f"event: error\ndata: {json.dumps(event['data'], ensure_ascii=False)}\n\n"
                    break
                    
            except queue.Empty:
                yield f"event: error\ndata: {json.dumps({'message': 'Timeout'}, ensure_ascii=False)}\n\n"
                break
        
        thread.join()
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


# ============================================================
# History API
# ============================================================

class HistoryRequest(BaseModel):
    session_id: str
    query: str


@router.post("/api/history")
def save_to_history(request: HistoryRequest):
    """
    Gem en søgning til historikken.
    
    Request body: {"session_id": "abc123", "query": "Hvad er befolkningstallet?"}
    """
    try:
        # Læs eksisterende historik
        if os.path.exists(HISTORY_FILE):
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                history = json.load(f)
        else:
            history = {"sessions": []}
        
        # Find eller opret session
        session = None
        for s in history["sessions"]:
            if s.get("id") == request.session_id:
                session = s
                break
        
        if session is None:
            # Opret ny session med næste ID
            next_id = len(history["sessions"]) + 1
            session = {
                "id": request.session_id,
                "display_id": next_id,
                "queries": []
            }
            history["sessions"].append(session)
        
        # Tilføj query
        session["queries"].append(request.query)
        
        # Gem til fil
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
        
        return {"status": "ok"}
        
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ============================================================
# Hello World API for test3
# ============================================================

@router.get("/api/hello")
def hello():
    """
    Simple hello world endpoint for test3 frontend.
    
    Returns: {"message": "hello world"}
    """
    return {"message": "hello world"}
