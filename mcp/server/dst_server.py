"""
dst_server.py - MCP-server til Danmarks Statistik
==================================================

Denne server tilbyder tools til at hente data fra Danmarks Statistik.

Andre kan bruge denne server:
- Fra Claude Desktop
- Fra egen kode (se ../agent/agent.py)

Kræver:
    pip install mcp httpx

Kør standalone (til test):
    python dst_server.py
"""

import sys
import json
import asyncio
import httpx


class DSTMCPServer:
    """MCP-server til Danmarks Statistik API."""
    
    def __init__(self):
        self.tools = {
            "søg_tabeller": {
                "description": "Søg efter tabeller i Danmarks Statistik. Brug denne først for at finde relevante tabeller.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "søgeord": {
                            "type": "string",
                            "description": "Emne at søge efter, fx 'befolkning', 'ledighed', 'inflation'"
                        }
                    },
                    "required": ["søgeord"]
                }
            },
            "hent_tabel_info": {
                "description": "Hent metadata for en tabel - viser hvilke variable og værdier der kan bruges.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "tabel_id": {
                            "type": "string",
                            "description": "Tabel-ID, fx 'FOLK1A', 'PRIS111'"
                        }
                    },
                    "required": ["tabel_id"]
                }
            },
            "hent_data": {
                "description": "Hent data fra en tabel. Brug 'hent_tabel_info' først for at se gyldige variable.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "tabel_id": {
                            "type": "string",
                            "description": "Tabel-ID, fx 'FOLK1A'"
                        },
                        "variable": {
                            "type": "array",
                            "description": "Variable-valg. Standard: seneste periode.",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "kode": {"type": "string"},
                                    "værdier": {"type": "array", "items": {"type": "string"}}
                                }
                            }
                        }
                    },
                    "required": ["tabel_id"]
                }
            }
        }
    
    async def handle_request(self, request: dict) -> dict:
        """Håndter en MCP-request."""
        
        method = request.get("method")
        request_id = request.get("id")
        
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {
                        "name": "dst-statistik",
                        "version": "1.0.0"
                    }
                }
            }
        
        elif method == "tools/list":
            tools_list = [
                {"name": name, **info}
                for name, info in self.tools.items()
            ]
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {"tools": tools_list}
            }
        
        elif method == "tools/call":
            tool_name = request["params"]["name"]
            arguments = request["params"].get("arguments", {})
            
            result = await self.call_tool(tool_name, arguments)
            
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]
                }
            }
        
        else:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {}
            }
    
    async def call_tool(self, name: str, arguments: dict) -> dict:
        """Kald et tool."""
        
        if name == "søg_tabeller":
            return await self.søg_tabeller(arguments.get("søgeord", ""))
        elif name == "hent_tabel_info":
            return await self.hent_tabel_info(arguments.get("tabel_id", ""))
        elif name == "hent_data":
            return await self.hent_data(
                arguments.get("tabel_id", ""),
                arguments.get("variable")
            )
        else:
            return {"error": f"Ukendt tool: {name}"}
    
    async def søg_tabeller(self, søgeord: str) -> dict:
        """Søg efter tabeller."""
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.statbank.dk/v1/tables",
                json={"lang": "da", "format": "JSON"}
            )
        
        if response.status_code != 200:
            return {"status": "error", "besked": f"API fejl: {response.status_code}"}
        
        tabeller = response.json()
        søgeord_lower = søgeord.lower()
        
        matches = [
            {"id": t["id"], "navn": t["text"]}
            for t in tabeller
            if søgeord_lower in t.get("text", "").lower()
        ][:10]
        
        if matches:
            return {"status": "success", "antal": len(matches), "tabeller": matches}
        else:
            return {"status": "no_matches", "besked": f"Ingen tabeller om '{søgeord}'"}
    
    async def hent_tabel_info(self, tabel_id: str) -> dict:
        """Hent tabelinfo."""
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.statbank.dk/v1/tableinfo",
                json={"table": tabel_id, "lang": "da", "format": "JSON"}
            )
        
        if response.status_code != 200:
            return {"status": "error", "besked": f"API fejl: {response.status_code}"}
        
        info = response.json()
        
        variable = []
        for v in info.get("variables", []):
            variable.append({
                "kode": v["id"],
                "navn": v["text"],
                "værdier_eksempel": [val["id"] for val in v.get("values", [])[:5]]
            })
        
        return {
            "status": "success",
            "tabel_id": info["id"],
            "navn": info["text"],
            "variable": variable
        }
    
    async def hent_data(self, tabel_id: str, variable: list = None) -> dict:
        """Hent data."""
        
        if variable is None:
            variable = [{"kode": "TID", "værdier": ["(1)"]}]
        
        api_variable = [
            {"code": v["kode"], "values": v["værdier"]}
            for v in variable
        ]
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.statbank.dk/v1/data",
                json={
                    "table": tabel_id,
                    "format": "CSV",
                    "lang": "da",
                    "variables": api_variable
                }
            )
        
        if response.status_code != 200:
            return {"status": "error", "besked": f"API fejl: {response.status_code}"}
        
        lines = response.text.strip().split("\n")
        if len(lines) < 2:
            return {"status": "error", "besked": "Ingen data"}
        
        headers = lines[0].replace("\ufeff", "").split(";")
        data = []
        for line in lines[1:]:
            values = line.split(";")
            data.append(dict(zip(headers, values)))
        
        return {
            "status": "success",
            "tabel_id": tabel_id,
            "antal_rækker": len(data),
            "data": data
        }
    
    async def run_stdio(self):
        """Kør serveren via stdin/stdout (til Claude Desktop)."""
        
        while True:
            line = await asyncio.get_event_loop().run_in_executor(None, sys.stdin.readline)
            if not line:
                break
            
            try:
                request = json.loads(line)
                response = await self.handle_request(request)
                print(json.dumps(response), flush=True)
            except json.JSONDecodeError:
                pass


async def main():
    server = DSTMCPServer()
    await server.run_stdio()


if __name__ == "__main__":
    asyncio.run(main())
