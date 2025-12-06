"""
tools.py - Tools til Danmarks Statistik API
============================================

Disse tools kalder det rigtige Danmarks Statistik API (api.statbank.dk).

Bruges af agent.py i samme mappe.
"""

import httpx

# Timeout-indstillinger (sekunder)
API_TIMEOUT = 30.0  # Max ventetid på API-svar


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
    Søg efter tabeller i Danmarks Statistik.
    
    Args:
        soegeord: Emne at søge efter, fx "befolkning", "ledighed", "inflation"
    
    Returns:
        Dict med matchende tabeller
    """
    url = "https://api.statbank.dk/v1/tables"
    body = {"lang": "da", "format": "JSON"}
    
    success, result = _handle_api_request(url, body, " (søgning)")
    if not success:
        return result
    response = result
    
    if response.status_code != 200:
        return {"status": "error", "besked": f"API fejl: {response.status_code}"}
    
    tabeller = response.json()
    
    # Filtrer på søgeord
    soegeord_lower = soegeord.lower()
    matches = [
        {"id": t["id"], "navn": t["text"]}
        for t in tabeller
        if soegeord_lower in t.get("text", "").lower()
    ][:10]  # Max 10 resultater
    
    if matches:
        return {"status": "success", "antal": len(matches), "tabeller": matches}
    else:
        return {"status": "no_matches", "besked": f"Ingen tabeller fundet om '{soegeord}'"}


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
    
    if response.status_code != 200:
        return {"status": "error", "besked": f"API fejl: {response.status_code}"}
    
    info = response.json()
    
    # Simplificer output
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
