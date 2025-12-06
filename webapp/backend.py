"""
backend.py - Web API til DST Statistik Agent
=============================================

Starter en webserver der:
1. Serverer frontend (static/)
2. Modtager spørgsmål via POST /chat (simpel) eller GET /chat/stream (SSE)
3. Kalder agent.py og returnerer svar + tool-kald

Kør:
    cd webapp
    uvicorn backend:app --reload

Åbn: http://localhost:8000
"""

import sys
import json
import queue
import threading
from pathlib import Path

# Tilføj direct/ til path så vi kan importere agent
sys.path.append(str(Path(__file__).parent.parent / "direct"))

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from agent import StatistikAgent

# Opret app
app = FastAPI(title="DST Statistik Agent")

# Server static filer (HTML, CSS, JS)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Opret agent (én gang)
agent = StatistikAgent()

# Session storage for samtalehistorik (in-memory)
# Key: session_id, Value: list of {role, content}
MAX_HISTORY = 3  # Max antal udvekslinger (user+assistant par)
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
    tokens: TokenInfo = None
    pris_dkk: float = None


@app.get("/")
def index():
    """Server frontend."""
    return FileResponse("static/index.html")


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """
    Modtag spørgsmål, kør agent, returner svar.
    
    Request body: {"message": "Hvad er befolkningstallet?"}
    Response: {"svar": "...", "iterationer": 3, "tool_kald": [...], "tokens": {...}, "pris_dkk": 0.01}
    """
    resultat = agent.kør(request.message, verbose=False)
    return ChatResponse(
        svar=resultat["svar"],
        iterationer=resultat["iterationer"],
        tool_kald=resultat["tool_kald"],
        tokens=resultat.get("tokens"),
        pris_dkk=resultat.get("pris_dkk")
    )


@app.get("/chat/stream")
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


if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
