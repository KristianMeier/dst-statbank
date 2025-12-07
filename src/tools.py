"""
tools.py - Tools til Danmarks Statistik API
============================================

Disse tools kalder det rigtige Danmarks Statistik API (api.statbank.dk).
Søgning bruger lokal cache (tabeller_statbank.json) for hurtigere svar.

Bruges af agent.py i samme mappe.
"""

import json
import httpx
from pathlib import Path

# Timeout-indstillinger (sekunder)
API_TIMEOUT = 30.0  # Max ventetid på API-svar

# Load lokal tabel-cache én gang ved opstart
_TABELLER_CACHE = None
_HINTS_CACHE = None

def _load_tabeller_cache():
    """Load tabeller fra lokal JSON-fil."""
    global _TABELLER_CACHE
    if _TABELLER_CACHE is None:
        cache_path = Path(__file__).parent.parent / "docs" / "tabeller_statbank.json"
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                _TABELLER_CACHE = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            _TABELLER_CACHE = []
    return _TABELLER_CACHE

def _load_hints():
    """Load søgetips fra hints-fil."""
    global _HINTS_CACHE
    if _HINTS_CACHE is None:
        hints_path = Path(__file__).parent / "tabel_hints.json"
        try:
            with open(hints_path, "r", encoding="utf-8") as f:
                _HINTS_CACHE = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            _HINTS_CACHE = {"søgetips": {}}
    return _HINTS_CACHE


def _handle_api_request(url: str, body: dict, context: str = "") -> tuple:
    """
    Wrapper for API-kald med timeout-håndtering.
    
    Returns:
        tuple: (success: bool, response_or_error: dict/Response)
    """
    try:
        response = httpx.post(url, json=body, timeout=API_TIMEOUT)
        return True, response
    except httpx.TimeoutException:
        return False, {
            "status": "timeout",
            "besked": f"⏱️ Danmarks Statistik API svarer ikke{context}. Prøv igen om lidt."
        }
    except httpx.RequestError as e:
        return False, {
            "status": "error", 
            "besked": f"🌐 Netværksfejl: Kunne ikke forbinde til Danmarks Statistik. ({str(e)[:50]})"
        }


def soeg_tabeller(soegeord: str) -> dict:
    """
    Søg efter tabeller i Danmarks Statistik (bruger lokal cache - HURTIG!).
    
    Args:
        soegeord: Emne at søge efter, fx "befolkning", "ledighed", "inflation"
    
    Returns:
        Dict med matchende tabeller
    """
    tabeller = _load_tabeller_cache()
    hints = _load_hints()
    
    if not tabeller:
        return {"status": "error", "besked": "Tabel-cache ikke tilgængelig"}
    
    # Tjek først om vi har direkte hints for søgeordet
    soegeord_lower = soegeord.lower().strip()
    soegeord_list = soegeord_lower.split()
    hint_tabeller = []
    for hint_key, tabel_ids in hints.get("søgetips", {}).items():
        # Match på hele ord (case-insensitive) for at undgå at "bil" matcher "stabilitet"
        hint_key_lower = hint_key.lower()
        if hint_key_lower == soegeord_lower or hint_key_lower in soegeord_list:
            hint_tabeller.extend(tabel_ids)
    
    matches = []
    
    # Først tilføj hint-tabeller hvis de findes
    if hint_tabeller:
        tabeller_dict = {t["id"]: t for t in tabeller}
        for tabel_id in hint_tabeller:
            if tabel_id in tabeller_dict:
                t = tabeller_dict[tabel_id]
                matches.append({
                    "id": t["id"], 
                    "navn": t["text"],
                    "variable": t.get("variables", []),
                    "anbefalet": True
                })
    
    # Derefter søg i tabel-navne og variables
    for t in tabeller:
        # Skip hvis allerede tilføjet via hints
        if any(m["id"] == t["id"] for m in matches):
            continue
            
        text_lower = t.get("text", "").lower()
        tabel_id_lower = t.get("id", "").lower()
        variables_lower = " ".join(t.get("variables", [])).lower()
        
        # Match hvis MINDST ÉT søgeord findes i teksten, ID eller variables
        if any(word in text_lower or word in tabel_id_lower or word in variables_lower for word in soegeord_list):
            matches.append({
                "id": t["id"], 
                "navn": t["text"],
                "variable": t.get("variables", [])
            })
        if len(matches) >= 20:  # Max 20 resultater
            break
    
    if matches:
        return {
            "status": "success", 
            "antal": len(matches), 
            "tabeller": matches,
            "total_tabeller": len(tabeller)
        }
    else:
        # Foreslå synonymer
        return {
            "status": "no_matches", 
            "besked": f"Ingen tabeller fundet om '{soegeord}'. Prøv andre søgeord eller synonymer."
        }


def hent_tabel_info(tabel_id: str) -> dict:
    """
    Hent metadata for en tabel (variable og deres gyldige værdier).
    
    Args:
        tabel_id: Tabel-ID, fx "FOLK1A", "PRIS111"
    
    Returns:
        Dict med tabelinfo og variable
    """
    url = "https://api.statbank.dk/v1/tableinfo"
    body = {"table": tabel_id, "lang": "da", "format": "JSON"}
    
    success, result = _handle_api_request(url, body, f" (tabel {tabel_id})")
    if not success:
        return result
    response = result
    
    if response.status_code == 400:
        return {"status": "error", "besked": f"Tabel '{tabel_id}' findes ikke eller er ugyldig. Brug soeg_tabeller() for at finde korrekt ID."}
    if response.status_code == 404:
        return {"status": "error", "besked": f"Tabel '{tabel_id}' findes ikke. Brug soeg_tabeller() for at finde korrekt ID."}
    if response.status_code != 200:
        return {"status": "error", "besked": f"API fejl: {response.status_code}"}
    
    info = response.json()
    
    # Simplificer output - inkluder ALLE værdier så Claude kan søge i dem
    variable = []
    for v in info.get("variables", []):
        values = v.get("values", [])
        
        # For variable med mange værdier (fx lande), lav en søgbar liste
        if len(values) > 20:
            # Giv et par eksempler + søgbar tekst-liste
            variable.append({
                "kode": v["id"],
                "navn": v["text"],
                "antal_værdier": len(values),
                "værdier_eksempel": [f"{val['id']}={val['text']}" for val in values[:10]],
                "alle_værdier": {val["text"].lower(): val["id"] for val in values}
            })
        else:
            # For få værdier, vis alle direkte
            variable.append({
                "kode": v["id"],
                "navn": v["text"],
                "værdier": [f"{val['id']}={val['text']}" for val in values]
            })
    
    return {
        "status": "success",
        "tabel_id": info["id"],
        "navn": info["text"],
        "variable": variable
    }


def hent_data(tabel_id: str, variable: list = None) -> dict:
    """
    Hent data fra en tabel.
    
    Args:
        tabel_id: Tabel-ID, fx "FOLK1A"
        variable: Liste af variable-valg, fx [{"kode": "TID", "vaerdier": ["(1)"]}]
                  Hvis None, hentes seneste periode.
    
    Returns:
        Dict med data
    """
    url = "https://api.statbank.dk/v1/data"
    
    # Default: hent seneste periode
    if variable is None:
        variable = [{"kode": "TID", "vaerdier": ["(1)"]}]
    
    # Konverter til API-format (accept both 'vaerdier' and 'værdier')
    api_variable = [
        {"code": v["kode"], "values": v.get("vaerdier", v.get("værdier", []))}
        for v in variable
    ]
    
    body = {
        "table": tabel_id,
        "format": "CSV",
        "lang": "da",
        "variables": api_variable
    }
    
    success, result = _handle_api_request(url, body, f" (data fra {tabel_id})")
    if not success:
        return result
    response = result
    
    if response.status_code == 400:
        return {"status": "error", "besked": f"Ugyldige variable for tabel '{tabel_id}'. Kald hent_tabel_info() først for at se gyldige koder."}
    if response.status_code == 404:
        return {"status": "error", "besked": f"Tabel '{tabel_id}' findes ikke. Brug soeg_tabeller() for at finde korrekt ID."}
    if response.status_code != 200:
        return {"status": "error", "besked": f"API fejl: {response.status_code}"}
    
    # Parse CSV
    lines = response.text.strip().split("\n")
    if len(lines) < 2:
        return {"status": "error", "besked": "Ingen data returneret"}
    
    headers = lines[0].replace("\ufeff", "").split(";")
    data = []
    for line in lines[1:]:
        values = line.split(";")
        row = dict(zip(headers, values))
        data.append(row)
    
    return {
        "status": "success",
        "tabel_id": tabel_id,
        "antal_rækker": len(data),
        "data": data
    }


# ============================================================
# TOOL DEFINITIONS FOR CLAUDE API
# ============================================================

TOOL_DEFINITIONS = [
    {
        "name": "soeg_tabeller",
        "description": "Søg efter tabeller i Danmarks Statistik. Brug denne først for at finde relevante tabeller.",
        "input_schema": {
            "type": "object",
            "properties": {
                "soegeord": {
                    "type": "string",
                    "description": "Emne at søge efter, fx 'befolkning', 'ledighed', 'inflation', 'bolig'"
                }
            },
            "required": ["soegeord"]
        }
    },
    {
        "name": "hent_tabel_info",
        "description": "Hent metadata for en tabel - viser hvilke variable og værdier der kan bruges.",
        "input_schema": {
            "type": "object",
            "properties": {
                "tabel_id": {
                    "type": "string",
                    "description": "Tabel-ID fra søgning, fx 'FOLK1A', 'PRIS111'"
                }
            },
            "required": ["tabel_id"]
        }
    },
    {
        "name": "hent_data",
        "description": "Hent data fra en tabel. Kan filtreres på variable.",
        "input_schema": {
            "type": "object",
            "properties": {
                "tabel_id": {
                    "type": "string",
                    "description": "Tabel-ID, fx 'FOLK1A'"
                },
                "variable": {
                    "type": "array",
                    "description": "Variable-valg. Hvis udeladt hentes seneste periode.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "kode": {"type": "string"},
                            "vaerdier": {"type": "array", "items": {"type": "string"}}
                        }
                    }
                }
            },
            "required": ["tabel_id"]
        }
    }
]

TOOL_FUNCTIONS = {
    "soeg_tabeller": soeg_tabeller,
    "hent_tabel_info": hent_tabel_info,
    "hent_data": hent_data
}


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":
    print("Test: soeg_tabeller('befolkning')")
    print(soeg_tabeller("befolkning"))
    
    print("\nTest: hent_data('FOLK1A')")
    print(hent_data("FOLK1A"))
