# DST Statistik Agent

En AI-agent der henter data fra Danmarks Statistik via naturligt sprog.

**Demo:** Spørg "Hvad er befolkningstallet i Danmark?" – agenten finder selv tabel og henter data.

---

## Hurtig start

### 1. Installer

```bash
pip install -r requirements.txt
```

### 2. Sæt API-nøgle

```bash
    export ANTHROPIC_API_KEY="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"
```

```powershell
    $env:ANTHROPIC_API_KEY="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"
```

### 3. Kør webapp

```bash
cd webapp
uvicorn backend:app --reload
```

Åbn: http://localhost:8000

---

## Deploy til Replit

Se [docs/REPLIT_DEPLOYMENT.md](docs/REPLIT_DEPLOYMENT.md) for trin-for-trin guide.

---

## Hvad det viser

```
┌─────────────────────────────────────────────────────────┐
│  📊 DST Statistik Agent                                 │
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

Du ser tydeligt:
- Hvilke **tools** agenten kalder
- At data kommer fra en **rigtig kilde** (Danmarks Statistik)
- Hvor mange **iterationer** agenten brugte

---

## Projektstruktur

```
dst-statistik/
│
├── webapp/                    ← WEBAPP DEMO
│   ├── backend.py             ← FastAPI server
│   └── static/                ← Frontend (HTML/CSS/JS)
│
├── direct/                    ← AGENT-LOGIK
│   ├── agent.py               ← Agenten
│   └── tools.py               ← Tools (kalder DST API)
│
├── mcp/                       ← MCP-SERVER (avanceret)
│   ├── server/                ← MCP-server (kan deles)
│   └── agent/                 ← Agent der bruger MCP
│
└── docs/                      ← DOKUMENTATION
    ├── MCP_documentation.md
    ├── DanmarksStatistikAPI_ToolDocumentation.md
    └── REPLIT_DEPLOYMENT.md
```

---

## Arkitektur

```
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   Browser    │ ───► │   FastAPI    │ ───► │   agent.py   │
│   (frontend) │ ◄─── │   (backend)  │ ◄─── │              │
└──────────────┘      └──────────────┘      └──────┬───────┘
                                                   │
                                                   ▼
                                            ┌──────────────┐
                                            │  DST API     │
                                            │  statbank.dk │
                                            └──────────────┘
```

---

## Tilgængelige tools

| Tool | Beskrivelse |
|------|-------------|
| `søg_tabeller` | Find tabeller om et emne (befolkning, inflation, osv.) |
| `hent_tabel_info` | Få metadata om en tabel (variable, koder) |
| `hent_data` | Hent data fra en tabel |

---

## Nyttige tabeller

| Tabel | Indhold |
|-------|---------|
| FOLK1A | Befolkningstal (kvartal) |
| PRIS111 | Forbrugerprisindeks / inflation |
| NAN1 | BNP og nationalregnskab |
| AUL01 | Arbejdsløshed |
| BY1 | Befolkning pr. by/kommune |

---

## Dokumentation

| Dokument | Indhold |
|----------|---------|
| [REPLIT_DEPLOYMENT.md](docs/REPLIT_DEPLOYMENT.md) | Deploy til Replit |
| [MCP_documentation.md](docs/MCP_documentation.md) | Hvad er MCP? |
| [DanmarksStatistikAPI_ToolDocumentation.md](docs/DanmarksStatistikAPI_ToolDocumentation.md) | DST API reference |

---

## Licens

MIT
