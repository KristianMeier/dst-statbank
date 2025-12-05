# MCP - Model Context Protocol
## Hvad det er, hvordan det virker, og hvornår du skal bruge det

---

# Del 1: Hvad er MCP?

## Den korte forklaring

MCP er en **standard for hvordan man deler tools**.

Det er IKKE:
- Et API
- En app
- En fil

Det ER:
- Et format (protokol)
- En måde at pakke tools ind på
- En industri-standard fra Anthropic

---

## Analogi: USB

| Før USB | Efter USB |
|---------|-----------|
| Hver enhed havde sit eget stik | Alle enheder bruger samme stik |
| Du skulle lære hvert stik | Du lærer ét stik |

| Før MCP | Efter MCP |
|---------|-----------|
| Hver service har sit eget API | Alle services tilbyder tools i samme format |
| Du skal lære hvert API | Du lærer én protokol |

---

## Hvad en MCP-server er

En MCP-server er et **kørende program** der:

1. Tilbyder tools (funktioner andre kan kalde)
2. Venter på requests
3. Udfører arbejdet
4. Returnerer resultater

```
┌─────────────┐                         ┌─────────────┐
│   Klient    │  ── JSON-besked ───►    │  MCP-server │
│             │  ◄── JSON-besked ──     │  (program)  │
└─────────────┘                         └─────────────┘
```

---

# Del 2: Hvordan MCP virker teknisk

## Kommunikationen

MCP er bare **JSON-beskeder frem og tilbage** mellem to programmer.

| Del | Format |
|-----|--------|
| Protokol | JSON-RPC 2.0 |
| Transport | stdio (stdin/stdout) eller HTTP |
| Beskeder | JSON |
| Server | Et program (Python, Node.js, osv.) |

---

## Eksempel på kommunikation

**Klient spørger: "Hvilke tools har du?"**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/list"
}
```

**Server svarer:**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "tools": [
      {
        "name": "hent_befolkningstal",
        "description": "Hent Danmarks befolkningstal",
        "inputSchema": {
          "type": "object",
          "properties": {
            "antal_kvartaler": {"type": "integer"}
          }
        }
      }
    ]
  }
}
```

**Klient kalder tool:**
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "hent_befolkningstal",
    "arguments": {"antal_kvartaler": 4}
  }
}
```

**Server svarer med data:**
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "TID;INDHOLD\n2025K1;5992734\n2025K2;5999677..."
      }
    ]
  }
}
```

---

# Del 3: Det simpleste eksempel

## To filer – det er MCP

### server.py
```python
"""Server der tilbyder ét tool: plus(a, b)"""

import sys
import json

def main():
    while True:
        line = sys.stdin.readline()
        if not line:
            break
        
        request = json.loads(line)
        method = request.get("method")
        request_id = request.get("id")
        
        if method == "tools/list":
            # Klienten spørger: "Hvilke tools har du?"
            response = {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "tools": [
                        {
                            "name": "plus",
                            "description": "Lægger to tal sammen",
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "a": {"type": "number"},
                                    "b": {"type": "number"}
                                },
                                "required": ["a", "b"]
                            }
                        }
                    ]
                }
            }
        
        elif method == "tools/call":
            tool_name = request["params"]["name"]
            args = request["params"]["arguments"]
            
            if tool_name == "plus":
                resultat = args["a"] + args["b"]
                response = {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "content": [{"type": "text", "text": str(resultat)}]
                    }
                }
        
        print(json.dumps(response), flush=True)

if __name__ == "__main__":
    main()
```

### client.py
```python
"""Klient der kalder serveren"""

import subprocess
import json

def send_request(process, request):
    line = json.dumps(request) + "\n"
    process.stdin.write(line)
    process.stdin.flush()
    response_line = process.stdout.readline()
    return json.loads(response_line)

def main():
    # Start serveren
    process = subprocess.Popen(
        ["python", "server.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True
    )
    
    # Spørg: Hvilke tools har du?
    response = send_request(process, {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/list"
    })
    print(f"Tools: {[t['name'] for t in response['result']['tools']]}")
    
    # Kald: plus(2, 3)
    response = send_request(process, {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "plus",
            "arguments": {"a": 2, "b": 3}
        }
    })
    print(f"Resultat: {response['result']['content'][0]['text']}")
    
    process.terminate()

if __name__ == "__main__":
    main()
```

### Output
```
Tools: ['plus']
Resultat: 5
```

**Det er MCP.** JSON-beskeder frem og tilbage mellem to programmer.

---

# Del 4: Hvem bruger MCP?

## Økosystemet

Firmaer laver MCP-servere så andre nemt kan bruge deres services:

| Firma | MCP-server | Tools |
|-------|------------|-------|
| Google | google-drive-mcp | list_files, read_file, create_file |
| Slack | slack-mcp | search_messages, post_message |
| GitHub | github-mcp | search_repos, read_file, create_issue |
| **Dig** | dst-mcp | søg_tabeller, hent_data |

---

## Idéen

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│   Google laver:     google-drive-mcp-server                     │
│   Slack laver:      slack-mcp-server                            │
│   GitHub laver:     github-mcp-server                           │
│   DU laver:         dst-mcp-server                              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
                              │
                   Alle bruger samme format (MCP)
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│   Enhver klient kan bruge dem ALLE                              │
│   uden at vide noget om Google/Slack/GitHub's interne API'er    │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

# Del 5: MCP vs. direkte tools

## To måder at gøre det samme

### Direkte (tools.py)

```
┌──────────┐
│ agent.py │
└────┬─────┘
     │
     ▼
┌──────────┐
│ tools.py │ ◄── Kun DIN kode kan bruge dette
└────┬─────┘
     │
     ▼
┌──────────┐
│   API    │
└──────────┘
```

### Via MCP

```
┌──────────┐
│ agent.py │
└────┬─────┘
     │
     ▼
┌────────────┐
│ MCP-server │ ◄── ALLE kan bruge dette
└─────┬──────┘
      │
      ▼
┌──────────┐
│   API    │
└──────────┘
```

---

## Sammenligning

| | tools.py | MCP-server |
|---|----------|------------|
| Format | Dit eget | Standardiseret |
| Kan andre bruge det? | Nej | Ja |
| Virker i Claude Desktop? | Nej | Ja |
| Kompleksitet | Simpel | Lidt mere |
| Deling | Del hele koden | Del kun serveren |

---

## Kodeforskellen

```python
# Direkte: Import tools
from tools import TOOL_FUNCTIONS
result = TOOL_FUNCTIONS["hent_data"](tabel_id="FOLK1A")

# MCP: Kald via protokol
result = mcp_client.call_tool("hent_data", {"tabel_id": "FOLK1A"})
```

Samme resultat. MCP er bare standardiseret.

---

# Del 6: Claude Desktop og MCP

## Sådan fungerer det

```
┌────────────────────┐
│  Du: "Hvad er      │
│  befolkningstallet │
│  i Danmark?"       │
└─────────┬──────────┘
          │
          ▼
┌────────────────────┐      ┌────────────────────┐      ┌─────────────────┐
│  Claude Desktop    │ ───► │  dst_mcp_server.py │ ───► │  api.statbank.dk│
│  "Jeg bruger mit   │ ◄─── │  (din kode)        │ ◄─── │                 │
│   DST-tool"        │      └────────────────────┘      └─────────────────┘
└─────────┬──────────┘
          │
          ▼
┌────────────────────┐
│  Claude: "Danmarks │
│  befolkning er     │
│  6.019.866"        │
└────────────────────┘
```

---

## Konfiguration

Tilføj til Claude Desktop config:

**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`
**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "dst-statistik": {
      "command": "python",
      "args": ["C:\\sti\\til\\dst_server.py"]
    }
  }
}
```

Genstart Claude Desktop. Færdig.

---

# Del 7: Vigtige pointer

## MCP-serveren indeholder INGEN API-nøgle

```python
# dst_mcp_server.py

# Ingen Anthropic API-nøgle her!
# Serveren kalder kun Danmarks Statistik:

async def _hent_befolkningstal():
    response = await client.post("https://api.statbank.dk/v1/data", ...)
    return response.text
```

**Hvem betaler for hvad:**

| Komponent | Hvem kalder Anthropic? | Hvem betaler? |
|-----------|------------------------|---------------|
| Din MCP-server | Slet ikke | - |
| Claude Desktop | Claude Desktop | Brugeren selv |
| Andens agent | Deres kode | Dem |

Du deler kun **adgang til data** – ikke adgang til Claude.

---

## Både agent og pipeline kan bruge MCP

MCP er bare tools. Hvem der bruger dem er ligegyldigt.

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│   dst-mcp-server                                                │
│   (dine tools)                                                  │
│                                                                 │
└───────────────────────────┬─────────────────────────────────────┘
                            │
          ┌─────────────────┼─────────────────┐
          │                 │                 │
          ▼                 ▼                 ▼
   ┌─────────────┐   ┌─────────────┐   ┌─────────────┐
   │   Agent     │   │  Pipeline   │   │  Claude     │
   │   (loop)    │   │  (hardkodet)│   │  Desktop    │
   └─────────────┘   └─────────────┘   └─────────────┘
```

**MCP = tools. Agent/pipeline = hvordan du bruger dem.**

---

## Tools kan gøre hvad som helst

```
Tool = en funktion du gør tilgængelig

Den kan:
  ├── Læse data (hent fil, hent statistik)
  ├── Skrive data (opret fil, gem noget)
  ├── Beregne noget (statistik, konvertering)
  ├── Kalde et API (DST, vejr, hvad som helst)
  ├── Styre noget (smart home, robot)
  └── Alt andet du kan kode
```

Google Drive MCP og din DST MCP er **samme koncept** – bare forskelligt indhold.

---

# Del 8: Hvornår MCP?

## MCP giver mening når:

- Du vil **dele tools** med andre
- Du vil bruge **Claude Desktop**
- Du vil være **kompatibel** med et økosystem
- Du bygger en **intern værktøjskasse** (flere MCP-servere)

## MCP giver IKKE mening når:

- Du bygger én app (brug direkte tools)
- Du vil have fuld kontrol over UX
- Brugerne ikke har Claude Desktop
- Du vil køre det på en server/i skyen

---

## Beslutningsdiagram

```
Skal andre bruge dine tools?
    │
    ├── Ja ──► MCP
    │
    └── Nej ──► Skal DU bruge Claude Desktop?
                    │
                    ├── Ja ──► MCP
                    │
                    └── Nej ──► Direkte tools (tools.py)
```

---

# Del 9: Distribution

## Sådan deler du en MCP-server

| Metode | Eksempel |
|--------|----------|
| **npm** (Node.js) | `npx @modelcontextprotocol/server-github` |
| **PyPI** (Python) | `pip install mcp-server-dst` |
| **GitHub** | Klon repo, kør lokalt |

---

## Hvad du kan sige

> "Installer min MCP-server med `pip install dst-mcp-server`.
> 
> Brug den i Claude Desktop – eller byg din egen agent oven på den."

---

# Del 10: Opsummering

```
┌────────────────────────────────────────────────────────────────┐
│                                                                │
│  MCP er en STANDARD FOR TOOLS.                                 │
│                                                                │
│  - Server: Et program der tilbyder tools                       │
│  - Klient: Et program der kalder tools                         │
│  - Format: JSON-beskeder (JSON-RPC 2.0)                        │
│                                                                │
│  MCP er som USB – en fælles standard så alt passer sammen.     │
│                                                                │
│  Du kan bruge MCP fra:                                         │
│  - Claude Desktop                                              │
│  - Din egen kode                                               │
│  - Andres kode                                                 │
│                                                                │
│  MCP-serveren indeholder INGEN API-nøgler.                     │
│  Du deler adgang til data – ikke adgang til Claude.            │
│                                                                │
│  Både agenter og pipelines kan bruge MCP.                      │
│  MCP er tools. Agent/pipeline er hvordan du bruger dem.        │
│                                                                │
└────────────────────────────────────────────────────────────────┘
```

---

# Sammenligning: Agent vs. MCP

| Begreb | Hvad det er | Spørgsmålet det besvarer |
|--------|-------------|--------------------------|
| **Agent** | En arkitektur (loop vs. pipeline) | Hvem beslutter flowet? |
| **MCP** | Et format for tools | Hvordan deler vi tools? |

De to ting er **ortogonale** – du kan kombinere dem frit:

| | Direkte tools | MCP tools |
|---|---------------|-----------|
| **Pipeline** | ✅ | ✅ |
| **Agent** | ✅ | ✅ |

---

# Links

- [MCP specifikation](https://spec.modelcontextprotocol.io/)
- [Officielle MCP-servere](https://github.com/modelcontextprotocol/servers)
- [Anthropic MCP dokumentation](https://docs.anthropic.com/en/docs/mcp)
