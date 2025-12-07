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
from config import (
    ANTHROPIC_API_KEY, CLAUDE_MODEL, MAX_SEARCH_ATTEMPTS,
    MESSAGES, SYSTEM_PROMPT
)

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
        self.client = Anthropic(api_key=ANTHROPIC_API_KEY)
        self.model = CLAUDE_MODEL
        self.system_prompt = SYSTEM_PROMPT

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
        logger.info(f"NY FORESPØRGSEL")
        logger.info("=" * 60)
        logger.info(f"USER: {spørgsmål}")
        
        if verbose:
            print(f"\n{'='*60}")
            print(f"SPØRGSMÅL: {spørgsmål}")
            print(f"{'='*60}\n")
        
        # Start med historik hvis den findes, ellers tom liste
        messages = list(historik) if historik else []
        
        # Log historik hvis den findes
        if historik:
            logger.info("--- HISTORIK ---")
            for msg in historik:
                role = "USER" if msg["role"] == "user" else "AGENT"
                content = msg["content"] if isinstance(msg["content"], str) else "[tool results]"
                logger.info(f"{role}: {content}")
            logger.info("--- SLUT HISTORIK ---")
        
        messages.append({"role": "user", "content": spørgsmål})
        iteration = 0
        tool_kald = []
        search_attempts = 0  # Tæller for soeg_tabeller kald
        
        # Token tracking
        total_input_tokens = 0
        total_output_tokens = 0
        
        # Vi bruger kun MAX_SEARCH_ATTEMPTS som begrænsning (typisk 5)
        # Agenten stopper når den har svaret eller nået max søgninger
        max_iterations = MAX_SEARCH_ATTEMPTS * 3  # Sikkerhedsgrænse
        
        while iteration < max_iterations:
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
                        logger.info(f"AGENT: {block.text}")
                        return self._make_result(
                            block.text, iteration, tool_kald,
                            total_input_tokens, total_output_tokens
                        )
                return self._make_result(
                    MESSAGES["no_response"], iteration, tool_kald,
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
                            
                            # Ved max søgninger: lad Claude vide det, så den selv kan formulere svar
                            if search_attempts >= MAX_SEARCH_ATTEMPTS:
                                logger.warning(f"Max søgeforsøg nået ({MAX_SEARCH_ATTEMPTS}) - giver Claude besked")
                                # I stedet for at afbryde, tilføjer vi en besked til Claude
                                # så den selv kan formulere et passende svar
                                tool_results.append({
                                    "type": "tool_result",
                                    "tool_use_id": block.id,
                                    "content": json.dumps({
                                        "status": "max_searches_reached",
                                        "besked": f"Du har nu søgt {MAX_SEARCH_ATTEMPTS} gange. Stop venligst med at søge og formuler et svar til brugeren. Forklar hvad du søgte efter og bed om hjælp til at omformulere."
                                    }, ensure_ascii=False)
                                })
                                tool_kald.append({"tool": tool_name, "input": tool_input})
                                continue  # Skip normal tool execution
                        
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
                            result = {"error": MESSAGES["unknown_tool"].format(tool_name=tool_name)}
                            logger.error(f"  Ukendt tool: {tool_name}")
                        
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result, ensure_ascii=False)
                        })
                
                messages.append({"role": "user", "content": tool_results})
        
        # Max iterationer nået - dette burde sjældent ske
        # Giv Claude en sidste chance for at svare
        logger.warning(f"Max iterationer nået ({max_iterations}) - beder Claude om at afslutte")
        
        messages.append({
            "role": "user", 
            "content": "Du har nået grænsen for antal forsøg. Giv venligst brugeren et svar nu - enten med de data du fandt, eller forklar hvad du prøvede og bed om hjælp."
        })
        
        try:
            final_response = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                system=self.system_prompt,
                messages=messages
            )
            
            if hasattr(final_response, 'usage'):
                total_input_tokens += final_response.usage.input_tokens
                total_output_tokens += final_response.usage.output_tokens
            
            for block in final_response.content:
                if hasattr(block, "text"):
                    return self._make_result(
                        block.text, iteration, tool_kald,
                        total_input_tokens, total_output_tokens
                    )
        except Exception as e:
            logger.error(f"Fejl ved final response: {e}")
        
        return self._make_result(
            MESSAGES["no_response"], iteration, tool_kald,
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

