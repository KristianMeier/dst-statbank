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
import os
import logging
from datetime import datetime
from anthropic import Anthropic
from tools import TOOL_DEFINITIONS, TOOL_FUNCTIONS

# API key: brug env var hvis tilgængelig (Replit), ellers fallback til hardcoded (lokal dev)
API_KEY = os.environ.get("ANTHROPIC_API_KEY", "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")

# Setup logging - both console and file
log_dir = os.path.dirname(os.path.abspath(__file__))
log_file = os.path.join(log_dir, 'agent.log')

# Create file handler
file_handler = logging.FileHandler(log_file, encoding='utf-8')
file_handler.setLevel(logging.DEBUG)
file_handler.setFormatter(logging.Formatter('%(asctime)s | %(levelname)-8s | %(message)s', datefmt='%Y-%m-%d %H:%M:%S'))

# Create console handler
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(logging.Formatter('%(asctime)s | %(levelname)-8s | %(message)s', datefmt='%H:%M:%S'))

# Setup logger
logger = logging.getLogger("DST-Agent")
logger.setLevel(logging.DEBUG)
logger.addHandler(file_handler)
logger.addHandler(console_handler)


class StatistikAgent:
    """
    Agent til Danmarks Statistik.
    
    Bruger Claude til at besvare spørgsmål om dansk statistik
    ved at kalde Danmarks Statistik API via tools.py.
    """
    
    def __init__(self):
        self.client = Anthropic(api_key=API_KEY)
        self.model = "claude-sonnet-4-5-20250929"
        self.max_iterations = 15  # Øget for komplekse spørgsmål
        
        self.system_prompt = """Du er en ekspert-assistent for Danmarks Statistik API.

Du har adgang til følgende tools:
- soeg_tabeller(soegeord): Søg efter tabeller om et emne
- hent_tabel_info(tabel_id): Hent metadata om en tabel (variable og gyldige værdier)
- hent_data(tabel_id, variable): Hent data fra en tabel

## VIGTIG ARBEJDSGANG - FØLG DENNE RÆKKEFØLGE!

1. **ALTID START MED soeg_tabeller** - søg efter relevante tabeller med et passende søgeord
2. Kald derefter hent_tabel_info for at finde de korrekte variabelkoder
3. Kald til sidst hent_data med de korrekte koder

**DU SKAL ALTID SØGE FØRST!** Også selvom du tror du kender tabel-ID'et.
Søgningen er hurtig (lokal cache) og viser brugeren at du arbejder.

## VARIABLE SYNTAKS

Når du kalder hent_data, brug variable-listen sådan:
- Brug "kode" for variabel-ID (fx "OMRÅDE", "KØN", "TID")
- Brug "vaerdier" for liste af værdikoder

**Tidsperiode genveje:**
- ["(1)"] = seneste periode
- ["(-n+6)"] = seneste 6 perioder
- ["(-n+12)"] = seneste 12 perioder

**Eksempler:**
- Hele landet: {"kode": "OMRÅDE", "vaerdier": ["000"]}
- Mænd: {"kode": "KØN", "vaerdier": ["1"]}
- Kvinder: {"kode": "KØN", "vaerdier": ["2"]}
- Seneste kvartal: {"kode": "TID", "vaerdier": ["(1)"]}
- Aarhus kommune: {"kode": "OMRÅDE", "vaerdier": ["751"]}

## REGION- OG KOMMUNEKODER

Regioner:
- 081 = Region Nordjylland
- 082 = Region Midtjylland  
- 083 = Region Syddanmark
- 084 = Region Hovedstaden
- 085 = Region Sjælland

Store kommuner:
- 101 = København
- 751 = Aarhus
- 461 = Odense
- 851 = Aalborg

## REGLER

1. Angiv ALTID kilde (tabel og periode) i dit svar
2. Vær præcis med tal
3. Hvis du er usikker på koder, kald hent_tabel_info først
4. Brug danske navne når du svarer brugeren

## DINE MULIGHEDER

Du har adgang til **alle 2.228 tabeller** i Danmarks Statistik via soeg_tabeller!
Søgningen er hurtig (lokal cache), så brug den gerne til at finde relevante tabeller.

Tabellerne dækker emner som:
- Befolkning, fødsler, dødsfald, indvandring
- Arbejdsmarked, ledighed, beskæftigelse
- Priser, inflation, forbrugerprisindeks
- Økonomi, BNP, handel, eksport/import
- Uddannelse, kriminalitet, sundhed
- Boliger, biler, transport, miljø
- Og meget mere!

**HVIS DU IKKE KAN FINDE DATA:**
Prøv andre søgeord. Hvis du stadig ikke finder noget, sig:
"Jeg kunne ikke finde en tabel om dette emne. Du kan selv søge på: https://www.statistikbanken.dk"

**HVIS API'ET TIMER UD (status: timeout):**
Sig: "Danmarks Statistik API svarer desværre ikke lige nu. Prøv venligst igen om et øjeblik."
Lad være med at prøve igen - brugeren kan selv stille spørgsmålet igen.

**ALDRIG opfind tal** - hvis du ikke kan finde data, sig det ærligt.
**ALDRIG gæt på koder** - brug hent_tabel_info for at finde de rigtige koder.

## SAMTALEHUKOMMELSE

Du kan se de seneste 3 beskeder i samtalen. Hvis brugeren spørger til noget du sagde tidligere,
og det ikke er i historikken, så forklar venligt:
"Jeg kan kun huske de seneste 3 udvekslinger i vores samtale for at holde omkostningerne nede.
Hvis du refererer til noget fra tidligere, så stil gerne spørgsmålet igen."""

    def kør(self, spørgsmål: str, verbose: bool = True, on_tool_call: callable = None, 
             historik: list = None) -> dict:
        """
        Kør agenten med et spørgsmål.
        
        Args:
            spørgsmål: Brugerens spørgsmål
            verbose: Print debug info til terminal
            on_tool_call: Callback function(tool_name, tool_input) der kaldes for hvert tool-kald
            historik: Liste af tidligere beskeder [{"role": "user"/"assistant", "content": "..."}]
        """
        
        # Log start
        logger.info("=" * 60)
        logger.info(f"NY FORESPØRGSEL: {spørgsmål}")
        logger.info("=" * 60)
        
        if verbose:
            print(f"\n{'='*60}")
            print(f"SPØRGSMÅL: {spørgsmål}")
            print(f"{'='*60}\n")
        
        # Start med historik hvis den findes, ellers tom liste
        messages = list(historik) if historik else []
        messages.append({"role": "user", "content": spørgsmål})
        iteration = 0
        tool_kald = []
        search_attempts = 0  # Tæller for soeg_tabeller kald
        max_search_attempts = 5  # Max antal søgninger før vi beder om hjælp
        
        # Token tracking
        total_input_tokens = 0
        total_output_tokens = 0
        
        while iteration < self.max_iterations:
            iteration += 1
            
            logger.debug(f"--- Iteration {iteration} ---")
            if verbose:
                print(f"--- Iteration {iteration} ---")
            
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=self.system_prompt,
                tools=TOOL_DEFINITIONS,
                messages=messages
            )
            
            # Track tokens from this response
            if hasattr(response, 'usage'):
                total_input_tokens += response.usage.input_tokens
                total_output_tokens += response.usage.output_tokens
                logger.debug(f"Tokens denne iteration: input={response.usage.input_tokens}, output={response.usage.output_tokens}")
            
            logger.debug(f"LLM beslutning: {response.stop_reason}")
            if verbose:
                print(f"Claude beslutter: {response.stop_reason}")
            
            # Færdig?
            if response.stop_reason == "end_turn":
                for block in response.content:
                    if hasattr(block, "text"):
                        logger.info(f"SVAR GENERERET ({len(block.text)} tegn)")
                        logger.debug(f"Svar: {block.text[:200]}...")
                        return self._make_result(
                            block.text, iteration, tool_kald,
                            total_input_tokens, total_output_tokens
                        )
                return self._make_result(
                    "Kunne ikke generere svar.", iteration, tool_kald,
                    total_input_tokens, total_output_tokens
                )
            
            # Tool brug?
            if response.stop_reason == "tool_use":
                messages.append({"role": "assistant", "content": response.content})
                
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        tool_name = block.name
                        tool_input = block.input
                        
                        # Log tool-kald
                        logger.info(f"TOOL CALL: {tool_name}")
                        logger.info(f"  Input: {json.dumps(tool_input, ensure_ascii=False)}")
                        
                        # Tæl søgeforsøg
                        if tool_name == "soeg_tabeller":
                            search_attempts += 1
                            logger.debug(f"  Søgeforsøg #{search_attempts}")
                            
                            # Afbryd hvis vi har nået max søgninger
                            if search_attempts >= max_search_attempts:
                                logger.warning(f"Max søgeforsøg nået ({max_search_attempts})")
                                no_result_msg = "Jeg blev lavet d. 6. december 2025 og er meget uerfaren til at søge. Kan du hjælpe mig lidt på vej med en omformulering af spørgsmålet?"
                                return self._make_result(
                                    no_result_msg, iteration, tool_kald,
                                    total_input_tokens, total_output_tokens
                                )
                        
                        tool_kald.append({"tool": tool_name, "input": tool_input})
                        
                        # Callback for live updates
                        if on_tool_call:
                            on_tool_call(tool_name, tool_input)
                        
                        if verbose:
                            print(f"  → {tool_name}({json.dumps(tool_input, ensure_ascii=False)[:50]}...)")
                        
                        # Kald tool
                        if tool_name in TOOL_FUNCTIONS:
                            result = TOOL_FUNCTIONS[tool_name](**tool_input)
                            logger.debug(f"  Tool resultat: {json.dumps(result, ensure_ascii=False)[:200]}...")
                        else:
                            result = {"error": f"Ukendt tool: {tool_name}"}
                            logger.error(f"  Ukendt tool: {tool_name}")
                        
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result, ensure_ascii=False)
                        })
                
                messages.append({"role": "user", "content": tool_results})
        
        logger.warning(f"Max iterationer nået ({self.max_iterations})")
        return self._make_result(
            "Max iterationer nået. Det er ikke gratis at spørge Anthropics A.I. Jeg var ikke god nok til at kunne besvare spørgsmålet på det givne antal iterationer.", iteration, tool_kald,
            total_input_tokens, total_output_tokens
        )
    
    def _make_result(self, svar: str, iterationer: int, tool_kald: list,
                     input_tokens: int, output_tokens: int) -> dict:
        """Lav resultat-dict med token-info."""
        total_tokens = input_tokens + output_tokens
        
        logger.info(f"FÆRDIG: {iterationer} iterationer, {len(tool_kald)} tool-kald, {total_tokens} tokens")
        logger.info("-" * 60)
        
        return {
            "svar": svar,
            "iterationer": iterationer,
            "tool_kald": tool_kald,
            "tokens": {
                "input": input_tokens,
                "output": output_tokens,
                "total": total_tokens
            }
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
