# Direct tilgang

Agent der bruger tools.py direkte - uden MCP.

---

## Hvornår bruge denne tilgang?

- Du bygger én applikation
- Du har ikke brug for at dele tools
- Du vil have det simpelt

---

## Filer

```
direct/
├── tools.py    ← Tools der kalder Danmarks Statistik API
└── agent.py    ← Agent der bruger tools.py
```

---

## Kør

```bash
export ANTHROPIC_API_KEY="din-nøgle"
python agent.py
```

---

## Forskellen fra MCP

```python
# Direct: Import tools direkte
from tools import TOOL_FUNCTIONS
result = TOOL_FUNCTIONS["hent_data"](tabel_id="FOLK1A")

# MCP: Kald via protokol
result = mcp_client.call_tool("hent_data", {"tabel_id": "FOLK1A"})
```

Samme resultat. MCP er bare en standardiseret måde at gøre det på.
