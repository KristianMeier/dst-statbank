"""
agent.py - Agent der bruger MCP-serveren
=========================================

Denne agent:
1. Starter MCP-serveren som subprocess
2. Henter tools fra serveren (via MCP-protokol)
3. Lader Claude bruge tools via MCP
4. Returnerer svar

Forskellen fra direct/agent.py:
- Tools kommer fra en EKSTERN server (MCP)
- Serveren kunne køre hvor som helst
- Andre kunne bruge samme server

Kræver:
    pip install anthropic httpx

Kør:
    export ANTHROPIC_API_KEY="din-nøgle"
    python agent.py
"""

import json
import subprocess
import sys
from anthropic import Anthropic


class MCPClient:
    """Simpel MCP-klient der kommunikerer med en server."""
    
    def __init__(self, server_command: list):
        self.process = subprocess.Popen(
            server_command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True
        )
        self.request_id = 0
        
        # Initialiser forbindelse
        self._send({"method": "initialize", "params": {}})
    
    def _send(self, request: dict) -> dict:
        """Send request og få svar."""
        self.request_id += 1
        request["jsonrpc"] = "2.0"
        request["id"] = self.request_id
        
        self.process.stdin.write(json.dumps(request) + "\n")
        self.process.stdin.flush()
        
        response_line = self.process.stdout.readline()
        return json.loads(response_line)
    
    def list_tools(self) -> list:
        """Hent liste af tilgængelige tools."""
        response = self._send({"method": "tools/list"})
        return response.get("result", {}).get("tools", [])
    
    def call_tool(self, name: str, arguments: dict) -> str:
        """Kald et tool og få resultat."""
        response = self._send({
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments}
        })
        content = response.get("result", {}).get("content", [])
        if content:
            return content[0].get("text", "")
        return ""
    
    def close(self):
        """Luk forbindelsen."""
        self.process.terminate()


class MCPStatistikAgent:
    """
    Agent der bruger MCP-server til Danmarks Statistik.
    
    Tools kommer fra MCP-serveren - ikke fra lokal kode.
    """
    
    def __init__(self, server_path: str = "../server/dst_server.py"):
        self.client = Anthropic()
        self.model = "claude-sonnet-4-20250514"
        self.max_iterations = 10
        
        # Start MCP-serveren
        print("Starter MCP-server...")
        self.mcp = MCPClient(["python", server_path])
        
        # Hent tools fra serveren
        self.tools = self.mcp.list_tools()
        print(f"Fandt {len(self.tools)} tools: {[t['name'] for t in self.tools]}")
        
        # Konverter til Anthropic-format
        self.tool_definitions = [
            {
                "name": t["name"],
                "description": t["description"],
                "input_schema": t["inputSchema"]
            }
            for t in self.tools
        ]
        
        self.system_prompt = """Du er en hjælpsom assistent for Danmarks Statistik.

ARBEJDSGANG:
1. Brug 'søg_tabeller' for at finde relevante tabeller
2. Brug evt. 'hent_tabel_info' for at se variable
3. Brug 'hent_data' for at hente data
4. Formuler et klart svar

VIGTIGE TABELLER:
- FOLK1A: Befolkningstal
- PRIS111: Inflation
- NAN1: BNP
- AUL01: Arbejdsløshed

Angiv altid kilde (tabel og periode)."""

    def kør(self, spørgsmål: str, verbose: bool = True) -> dict:
        """Kør agenten."""
        
        if verbose:
            print(f"\n{'='*60}")
            print(f"SPØRGSMÅL: {spørgsmål}")
            print(f"{'='*60}\n")
        
        messages = [{"role": "user", "content": spørgsmål}]
        iteration = 0
        tool_kald = []
        
        while iteration < self.max_iterations:
            iteration += 1
            
            if verbose:
                print(f"--- Iteration {iteration} ---")
            
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=self.system_prompt,
                tools=self.tool_definitions,
                messages=messages
            )
            
            if verbose:
                print(f"Claude beslutter: {response.stop_reason}")
            
            if response.stop_reason == "end_turn":
                for block in response.content:
                    if hasattr(block, "text"):
                        return {
                            "svar": block.text,
                            "iterationer": iteration,
                            "tool_kald": tool_kald
                        }
                return {
                    "svar": "Kunne ikke generere svar.",
                    "iterationer": iteration,
                    "tool_kald": tool_kald
                }
            
            if response.stop_reason == "tool_use":
                messages.append({"role": "assistant", "content": response.content})
                
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        tool_name = block.name
                        tool_input = block.input
                        
                        tool_kald.append({"tool": tool_name, "input": tool_input})
                        
                        if verbose:
                            print(f"  → Kalder MCP: {tool_name}(...)")
                        
                        # Kald tool VIA MCP-SERVER
                        result = self.mcp.call_tool(tool_name, tool_input)
                        
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result
                        })
                
                messages.append({"role": "user", "content": tool_results})
        
        return {
            "svar": "Max iterationer nået.",
            "iterationer": iteration,
            "tool_kald": tool_kald
        }
    
    def close(self):
        """Luk MCP-forbindelsen."""
        self.mcp.close()


def main():
    agent = MCPStatistikAgent()
    
    try:
        spørgsmål = [
            "Hvad er befolkningstallet i Danmark?",
            "Hvordan har inflationen udviklet sig de seneste 12 måneder?",
        ]
        
        for sp in spørgsmål:
            resultat = agent.kør(sp)
            
            print(f"\n{'='*60}")
            print(f"SVAR: {resultat['svar']}")
            print(f"Iterationer: {resultat['iterationer']}")
            print(f"Tools brugt: {[t['tool'] for t in resultat['tool_kald']]}")
            print(f"{'='*60}\n")
            
            input("Tryk ENTER for næste spørgsmål...")
    
    finally:
        agent.close()


if __name__ == "__main__":
    main()
