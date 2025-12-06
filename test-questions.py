"""
test-questions.py - Komplet test af DST Statistik Agent
========================================================

Kører alle 38 testspørgsmål og logger detaljeret til test-questions.log

Usage:
    python test-questions.py              # Kør alle spørgsmål
    python test-questions.py --quick      # Kun første 5 spørgsmål
    python test-questions.py --resume N   # Start fra spørgsmål N
"""

import sys
import os
import json
import logging
from datetime import datetime
from pathlib import Path

# Tilføj direct-mappen til path
sys.path.insert(0, str(Path(__file__).parent / "direct"))

from agent import StatistikAgent

# ============================================================
# TESTSPØRGSMÅL
# ============================================================

ALLE_TESTSPØRGSMÅL = [
    # Originale 10 (testede først)
    "Hvor mange bor der i Danmark?",
    "Hvad er arbejdsløsheden lige nu?",
    "Hvor mange biler er der i Danmark?",
    "Hvad tjener en gennemsnitsdansker?",
    "Hvor mange flygtninge fra Ukraine er kommet til DK?",
    "Hvad er inflationen?",
    "Hvor mange dør af kræft om året?",
    "Hvad er CO2-udledningen i Danmark?",
    "Hvor stor er statsgælden?",
    "Hvor mange får SU?",
    
    # Yderligere fra udvikling
    "Hvad er befolkningstallet?",
    "Hvad er befolkningen i København?",
    "Hvor mange bor der i Aarhus?",
    "Hvad er BNP?",
    "Hvad er lønnen for sygeplejersker?",
    "Hvad er huspriser i Danmark?",
    "Hvor mange er i arbejde?",
    "Hvad er ledigheden?",
    
    # 20 nye
    "Hvor mange børn bliver født om året?",
    "Hvad er den gennemsnitlige levealder?",
    "Hvor mange indvandrere bor i Danmark?",
    "Hvor mange får folkepension?",
    "Hvad er kriminaliteten i Danmark?",
    "Hvor mange indbrud sker der om året?",
    "Hvad er elprisen?",
    "Hvor meget affald producerer Danmark?",
    "Hvor mange svin er der i Danmark?",
    "Hvad eksporterer Danmark mest af?",
    "Hvor mange turister besøger Danmark?",
    "Hvad er boligpriserne i København?",
    "Hvor mange studerer på universitetet?",
    "Hvor mange tager gymnasiet?",
    "Hvad er den gennemsnitlige husstandsindkomst?",
    "Hvor mange er på kontanthjælp?",
    "Hvad er forbruget af medicin i Danmark?",
    "Hvor mange får dagpenge?",
    "Hvad er renten på boliglån?",
    "Hvor mange pendler til arbejde?",
]

# ============================================================
# LOGGING SETUP
# ============================================================

def setup_logging():
    """Konfigurer logging til både fil og konsol."""
    
    log_file = Path(__file__).parent / "test-questions.log"
    
    # Opret logger
    logger = logging.getLogger("DST_TEST")
    logger.setLevel(logging.DEBUG)
    
    # Fjern eksisterende handlers
    logger.handlers.clear()
    
    # Fil handler - detaljeret logging
    file_handler = logging.FileHandler(log_file, mode='a', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_format = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_format)
    logger.addHandler(file_handler)
    
    # Konsol handler - mindre detaljeret
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter('%(message)s')
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)
    
    return logger, log_file


# ============================================================
# TEST RUNNER
# ============================================================

class TestRunner:
    """Kører tests og logger resultater."""
    
    def __init__(self, logger):
        self.logger = logger
        self.agent = StatistikAgent()
        self.results = []
        
    def log_separator(self, char="=", length=80):
        """Log en separator-linje."""
        self.logger.info(char * length)
        
    def log_header(self, text):
        """Log en header."""
        self.log_separator()
        self.logger.info(text)
        self.log_separator()
        
    def run_single_question(self, idx: int, question: str) -> dict:
        """
        Kør et enkelt spørgsmål og log alt.
        
        Returns:
            dict med resultat-info
        """
        start_time = datetime.now()
        
        # Log spørgsmål
        self.log_separator("-", 80)
        self.logger.info(f"SPØRGSMÅL {idx}/{len(ALLE_TESTSPØRGSMÅL)}: {question}")
        self.log_separator("-", 80)
        
        # Track tool calls
        tool_calls_log = []
        
        def on_tool_call(tool_name, tool_input):
            """Callback for hver tool-kald."""
            call_info = {
                "tool": tool_name,
                "input": tool_input,
                "timestamp": datetime.now().isoformat()
            }
            tool_calls_log.append(call_info)
            
            # Log tool call
            input_str = json.dumps(tool_input, ensure_ascii=False)
            if len(input_str) > 200:
                input_str = input_str[:200] + "..."
            self.logger.debug(f"  TOOL CALL: {tool_name}")
            self.logger.debug(f"    Input: {input_str}")
        
        # Kør agenten
        try:
            result = self.agent.kør(
                spørgsmål=question,
                verbose=False,  # Vi håndterer selv logging
                on_tool_call=on_tool_call
            )
            success = True
            error = None
        except Exception as e:
            result = {
                "svar": f"FEJL: {str(e)}",
                "iterationer": 0,
                "tool_kald": [],
                "tokens": {"input": 0, "output": 0, "total": 0},
                "pris_dkk": 0
            }
            success = False
            error = str(e)
            self.logger.error(f"  EXCEPTION: {e}")
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Log resultat
        self.logger.info(f"  Iterationer: {result['iterationer']}")
        self.logger.info(f"  Tool-kald: {len(result['tool_kald'])}")
        self.logger.info(f"  Tid: {duration:.1f}s")
        self.logger.info(f"  Tokens: {result['tokens']['total']} (input: {result['tokens']['input']}, output: {result['tokens']['output']})")
        self.logger.info(f"  Pris: {result['pris_dkk']:.4f} DKK")
        
        # Log tool-kald detaljer
        if result['tool_kald']:
            self.logger.debug("  Tool-kald detaljer:")
            for i, tc in enumerate(result['tool_kald'], 1):
                tool_name = tc['tool']
                tool_input = json.dumps(tc['input'], ensure_ascii=False)
                if len(tool_input) > 100:
                    tool_input = tool_input[:100] + "..."
                self.logger.debug(f"    {i}. {tool_name}({tool_input})")
        
        # Log svar (forkortet)
        svar = result['svar']
        if len(svar) > 500:
            svar_log = svar[:500] + "..."
        else:
            svar_log = svar
        self.logger.info(f"  SVAR: {svar_log}")
        
        # Gem komplet resultat
        result_entry = {
            "idx": idx,
            "question": question,
            "success": success,
            "error": error,
            "iterations": result['iterationer'],
            "tool_calls": len(result['tool_kald']),
            "tool_call_details": result['tool_kald'],
            "tokens": result['tokens'],
            "price_dkk": result['pris_dkk'],
            "duration_seconds": duration,
            "answer": result['svar'],
            "timestamp": start_time.isoformat()
        }
        
        self.results.append(result_entry)
        return result_entry
    
    def run_all(self, start_from: int = 1, limit: int = None):
        """
        Kør alle testspørgsmål.
        
        Args:
            start_from: Start fra dette spørgsmål-nummer (1-indexed)
            limit: Max antal spørgsmål at køre (None = alle)
        """
        questions_to_run = ALLE_TESTSPØRGSMÅL[start_from-1:]
        if limit:
            questions_to_run = questions_to_run[:limit]
        
        total = len(questions_to_run)
        
        # Log start
        self.log_header(f"DST STATISTIK AGENT - TEST RUN")
        self.logger.info(f"Tidspunkt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.logger.info(f"Antal spørgsmål: {total}")
        self.logger.info(f"Start fra: #{start_from}")
        if limit:
            self.logger.info(f"Limit: {limit}")
        self.log_separator()
        
        # Kør hvert spørgsmål
        for i, question in enumerate(questions_to_run, start=start_from):
            self.run_single_question(i, question)
            print()  # Blank linje mellem spørgsmål
        
        # Generer sammenfatning
        self.log_summary()
        
    def log_summary(self):
        """Log en sammenfatning af alle resultater."""
        
        if not self.results:
            self.logger.warning("Ingen resultater at opsummere.")
            return
            
        self.log_header("SAMMENFATNING")
        
        # Statistik
        total = len(self.results)
        successes = sum(1 for r in self.results if r['success'])
        failures = total - successes
        
        total_iterations = sum(r['iterations'] for r in self.results)
        avg_iterations = total_iterations / total if total > 0 else 0
        
        total_tool_calls = sum(r['tool_calls'] for r in self.results)
        avg_tool_calls = total_tool_calls / total if total > 0 else 0
        
        total_tokens = sum(r['tokens']['total'] for r in self.results)
        total_price = sum(r['price_dkk'] for r in self.results)
        
        total_duration = sum(r['duration_seconds'] for r in self.results)
        avg_duration = total_duration / total if total > 0 else 0
        
        # Log statistik
        self.logger.info(f"Total spørgsmål kørt: {total}")
        self.logger.info(f"Succesfulde: {successes} ({100*successes/total:.1f}%)")
        self.logger.info(f"Fejlede: {failures}")
        self.logger.info("")
        self.logger.info(f"Total iterationer: {total_iterations}")
        self.logger.info(f"Gennemsnit iterationer: {avg_iterations:.2f}")
        self.logger.info("")
        self.logger.info(f"Total tool-kald: {total_tool_calls}")
        self.logger.info(f"Gennemsnit tool-kald: {avg_tool_calls:.2f}")
        self.logger.info("")
        self.logger.info(f"Total tokens: {total_tokens:,}")
        self.logger.info(f"Total pris: {total_price:.4f} DKK")
        self.logger.info("")
        self.logger.info(f"Total tid: {total_duration:.1f}s ({total_duration/60:.1f} min)")
        self.logger.info(f"Gennemsnit tid pr. spørgsmål: {avg_duration:.1f}s")
        
        # Find outliers
        self.log_separator("-", 40)
        self.logger.info("OUTLIERS:")
        
        # Flest iterationer
        max_iter = max(self.results, key=lambda r: r['iterations'])
        self.logger.info(f"  Flest iterationer: #{max_iter['idx']} med {max_iter['iterations']} iterationer")
        self.logger.info(f"    \"{max_iter['question']}\"")
        
        # Længst tid
        max_dur = max(self.results, key=lambda r: r['duration_seconds'])
        self.logger.info(f"  Længst tid: #{max_dur['idx']} med {max_dur['duration_seconds']:.1f}s")
        self.logger.info(f"    \"{max_dur['question']}\"")
        
        # Flest tokens
        max_tok = max(self.results, key=lambda r: r['tokens']['total'])
        self.logger.info(f"  Flest tokens: #{max_tok['idx']} med {max_tok['tokens']['total']:,}")
        self.logger.info(f"    \"{max_tok['question']}\"")
        
        # Iteration distribution
        self.log_separator("-", 40)
        self.logger.info("ITERATION FORDELING:")
        iter_counts = {}
        for r in self.results:
            n = r['iterations']
            iter_counts[n] = iter_counts.get(n, 0) + 1
        
        for n in sorted(iter_counts.keys()):
            bar = "█" * iter_counts[n]
            self.logger.info(f"  {n} iterationer: {iter_counts[n]:2d} {bar}")
        
        # Fejlede spørgsmål
        if failures > 0:
            self.log_separator("-", 40)
            self.logger.info("FEJLEDE SPØRGSMÅL:")
            for r in self.results:
                if not r['success']:
                    self.logger.info(f"  #{r['idx']}: {r['question']}")
                    self.logger.info(f"    Fejl: {r['error']}")
        
        # Gem JSON resultat
        self.save_results_json()
        
        self.log_separator()
        
    def save_results_json(self):
        """Gem resultater som JSON."""
        json_file = Path(__file__).parent / "test-questions-results.json"
        
        summary = {
            "run_timestamp": datetime.now().isoformat(),
            "total_questions": len(self.results),
            "successes": sum(1 for r in self.results if r['success']),
            "total_iterations": sum(r['iterations'] for r in self.results),
            "total_tokens": sum(r['tokens']['total'] for r in self.results),
            "total_price_dkk": sum(r['price_dkk'] for r in self.results),
            "total_duration_seconds": sum(r['duration_seconds'] for r in self.results),
            "results": self.results
        }
        
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"Resultater gemt til: {json_file}")


# ============================================================
# MAIN
# ============================================================

def main():
    """Hovedfunktion."""
    
    # Parse argumenter
    start_from = 1
    limit = None
    
    args = sys.argv[1:]
    
    if "--quick" in args:
        limit = 5
        print("Quick mode: Kører kun 5 spørgsmål")
    
    if "--limit" in args:
        idx = args.index("--limit")
        if idx + 1 < len(args):
            limit = int(args[idx + 1])
            print(f"Limit: Kører kun {limit} spørgsmål")
    
    if "--resume" in args:
        idx = args.index("--resume")
        if idx + 1 < len(args):
            start_from = int(args[idx + 1])
            print(f"Resuming fra spørgsmål #{start_from}")
    
    # Setup logging
    logger, log_file = setup_logging()
    print(f"Logger til: {log_file}")
    print()
    
    # Kør tests
    runner = TestRunner(logger)
    runner.run_all(start_from=start_from, limit=limit)
    
    print()
    print(f"Se detaljeret log i: {log_file}")


if __name__ == "__main__":
    main()