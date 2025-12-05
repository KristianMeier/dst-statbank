# Webapp Demo

Chat-interface til DST Statistik Agent.

---

## Screenshot

```
┌─────────────────────────────────────────────────────────┐
│  📊 DST Statistik Agent                                 │
│  Spørg om dansk statistik                               │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Bruger: Hvad er befolkningstallet i Danmark?           │
│                                                         │
│  🔧 søg_tabeller (søgeord: "befolkning")               │
│  🔧 hent_data (tabel_id: "FOLK1A")                     │
│                                                         │
│  Assistant: Danmarks befolkning er 6.019.866            │
│             (4. kvartal 2025)                           │
│             3 iterationer                               │
│                                                         │
├─────────────────────────────────────────────────────────┤
│  [Skriv dit spørgsmål...]                    [Send]     │
└─────────────────────────────────────────────────────────┘
```

---

## Installation

```bash
# Fra projektets rod
pip install fastapi uvicorn

# Eller tilføj til requirements.txt
```

---

## Kør

```bash
cd webapp
uvicorn backend:app --reload
```

Åbn: http://localhost:8000

---

## Arkitektur

```
Browser                    Backend                     Agent
   │                          │                          │
   │  POST /chat              │                          │
   │  {"message": "..."}      │                          │
   │ ────────────────────►    │                          │
   │                          │   agent.kør(message)     │
   │                          │ ────────────────────►    │
   │                          │                          │
   │                          │   {svar, tool_kald}      │
   │                          │ ◄────────────────────    │
   │                          │                          │
   │  {svar, tool_kald, ...}  │                          │
   │ ◄────────────────────    │                          │
```

---

## Filer

| Fil | Formål |
|-----|--------|
| `backend.py` | FastAPI server – importerer agent fra `../direct/` |
| `static/index.html` | Chat-interface |
| `static/style.css` | Styling |
| `static/app.js` | Frontend-logik (send/modtag beskeder) |

---

## Vigtigt

Backend importerer agenten fra `../direct/agent.py`:

```python
sys.path.append("../direct")
from agent import StatistikAgent
```

Så al agent-logik forbliver ét sted.
