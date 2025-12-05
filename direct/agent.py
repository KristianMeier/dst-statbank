"""
agent.py - DST Statistik Agent
==============================

Denne agent:
1. Modtager et spørgsmål
2. Lader Claude beslutte hvilke tools der skal bruges
3. Kalder tools.py for at hente data fra Danmarks Statistik
4. Returnerer svar

Kræver: 
    pip install anthropic httpx
"""

import json
from anthropic import Anthropic
from tools import TOOL_DEFINITIONS, TOOL_FUNCTIONS


class StatistikAgent:
    """
    Agent til Danmarks Statistik.
    
    Bruger Claude til at besvare spørgsmål om dansk statistik
    ved at kalde Danmarks Statistik API via tools.py.
    """
    
    def __init__(self):
        # API key
        self.client = Anthropic(api_key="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")
        self.model = "claude-sonnet-4-5-20250929"
        self.max_iterations = 10
        
        self.system_prompt = """Du er en hjælpsom assistent for Danmarks Statistik.

Din opgave er at besvare spørgsmål om dansk statistik ved at bruge de tilgængelige værktøjer.

ARBEJDSGANG:
1. Brug først 'soeg_tabeller' for at finde relevante tabeller
2. Brug evt. 'hent_tabel_info' for at se variable og værdier
3. Brug 'hent_data' for at hente selve data
4. Formuler et klart svar til brugeren

VIGTIGE TABELLER:
- FOLK1A: Befolkningstal (kvartal)
- PRIS111: Forbrugerprisindeks/inflation
- NAN1: BNP og nationalregnskab
- AUL01: Arbejdsløshed

Vær præcis med tal og angiv altid kilde (tabel og periode)."""

    def kør(self, spørgsmål: str, verbose: bool = True) -> dict:
        """Kør agenten med et spørgsmål."""
        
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
                tools=TOOL_DEFINITIONS,
                messages=messages
            )
            
            if verbose:
                print(f"Claude beslutter: {response.stop_reason}")
            
            # Færdig?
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
            
            # Tool brug?
            if response.stop_reason == "tool_use":
                messages.append({"role": "assistant", "content": response.content})
                
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        tool_name = block.name
                        tool_input = block.input
                        
                        tool_kald.append({"tool": tool_name, "input": tool_input})
                        
                        if verbose:
                            print(f"  → {tool_name}({json.dumps(tool_input, ensure_ascii=False)[:50]}...)")
                        
                        # Kald tool
                        if tool_name in TOOL_FUNCTIONS:
                            result = TOOL_FUNCTIONS[tool_name](**tool_input)
                        else:
                            result = {"error": f"Ukendt tool: {tool_name}"}
                        
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result, ensure_ascii=False)
                        })
                
                messages.append({"role": "user", "content": tool_results})
        
        return {
            "svar": "Max iterationer nået.",
            "iterationer": iteration,
            "tool_kald": tool_kald
        }


def main():
    """Demo af agenten."""
    
    agent = StatistikAgent()
    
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


if __name__ == "__main__":
    main()
