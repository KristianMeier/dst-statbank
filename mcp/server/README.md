# DST MCP-server

MCP-server til Danmarks Statistiks API.

---

## Hvad er dette?

En server der tilbyder tools til at hente dansk statistik - i MCP-format.

MCP (Model Context Protocol) er en standard, så alle kan bruge disse tools:
- Claude Desktop
- Din egen agent
- Andres agenter

---

## Installation

```bash
pip install httpx
```

---

## Brug

### Fra Claude Desktop

Tilføj til din config:

```json
{
  "mcpServers": {
    "dst-statistik": {
      "command": "python",
      "args": ["/sti/til/dst_server.py"]
    }
  }
}
```

### Fra egen kode

Se `../agent/agent.py` for eksempel.

---

## Tools

| Tool | Input | Output |
|------|-------|--------|
| `søg_tabeller` | `{"søgeord": "befolkning"}` | Liste af matchende tabeller |
| `hent_tabel_info` | `{"tabel_id": "FOLK1A"}` | Metadata og variable |
| `hent_data` | `{"tabel_id": "FOLK1A"}` | Data fra tabellen |

---

## Eksempel

```
Request:  {"method": "tools/call", "params": {"name": "hent_data", "arguments": {"tabel_id": "FOLK1A"}}}

Response: {"result": {"content": [{"text": "{\"status\": \"success\", \"data\": [{\"TID\": \"2025K4\", \"INDHOLD\": \"6019866\"}]}"}]}}
```
