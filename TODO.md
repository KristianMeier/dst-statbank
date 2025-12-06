# TODO - Forbedringer til DST Statistik Agent

## ✅ IMPLEMENTERET

- [x] Bedre 404-fejlbesked i `hent_tabel_info()`
- [x] Bedre 400/404-fejlbesked i `hent_data()`
- [x] Fix hint-matching til hele ord (undgår at "bil" matcher "stabilitet")

---

## 🍊 MEDIUM WINS (Moderat kompleksitet)

### 4. Relevans-scoring af søgeresultater
**Fil:** `tools.py` → `soeg_tabeller()`

**Problem:** Alle matches behandles ens. En tabel hvor søgeordet er i NAVNET er mere relevant end en hvor det kun er i variables.

**Løsning:**
```python
def score_match(t, soegeord_list):
    score = 0
    text_lower = t.get("text", "").lower()
    tabel_id_lower = t.get("id", "").lower()
    variables_lower = " ".join(t.get("variables", [])).lower()
    
    for word in soegeord_list:
        if word in tabel_id_lower:
            score += 3  # Højest: match i tabel-ID
        if word in text_lower:
            score += 2  # Mellem: match i navn
        if word in variables_lower:
            score += 1  # Lavest: match i variables
    return score

# Saml alle matches, sortér efter score, returner top 20
all_matches = [...]
all_matches.sort(key=lambda m: m["score"], reverse=True)
matches = all_matches[:20]
```

**Risiko:** ⭐⭐ Moderat - kræver omskrivning af søgelogik

---

### 5. Begræns `alle_værdier` dict størrelse
**Fil:** `tools.py` → `hent_tabel_info()`

**Problem:** Nogle tabeller har 1000+ værdier → enormt API-svar → mange tokens

**Nuværende:**
```python
"alle_værdier": {val["text"].lower(): val["id"] for val in values}
```

**Løsning:**
```python
# Begræns til 200 værdier
alle_v = {val["text"].lower(): val["id"] for val in values[:200]}
if len(values) > 200:
    alle_v["_note"] = f"Viser 200 af {len(values)} værdier"
```

**Risiko:** ⭐⭐ Moderat - Claude kan misse værdier der ikke er i top 200

---

## 🍋 STØRRE ÆNDRINGER (Højere kompleksitet/risiko)

### 6. Søgning stopper for tidligt
**Fil:** `tools.py` → `soeg_tabeller()`

**Problem:** Vi stopper ved første 20 matches, ikke de BEDSTE 20

**Nuværende:**
```python
if len(matches) >= 20:
    break
```

**Løsning:** Fjern `break`, saml alle matches, sortér, returner top 20

**Risiko:** ⭐⭐⭐ Moderat-høj - kan gøre søgning langsommere (men vi har 2228 tabeller, så burde være OK)

---

### 7. Validering af variable-input
**Fil:** `tools.py` → `hent_data()`

**Problem:** Ingen validering af at `variable` har korrekt struktur

**Løsning:**
```python
def hent_data(tabel_id: str, variable: list = None) -> dict:
    # Valider input
    if variable is not None:
        if not isinstance(variable, list):
            return {"status": "error", "besked": "variable skal være en liste"}
        for v in variable:
            if not isinstance(v, dict) or "kode" not in v:
                return {"status": "error", "besked": "Hver variabel skal have 'kode' og 'vaerdier'"}
```

**Risiko:** ⭐⭐⭐ Moderat - kan afvise gyldige requests ved edge cases

---

## ✅ ALLEREDE FIXET

- [x] Søgning i `variables` (ikke kun `text` og `id`)
- [x] Timeout-håndtering (30 sek)
- [x] Hint-system med 100+ søgeord
- [x] Lokal cache for hurtig søgning

---

## 📊 Prioriteret rækkefølge

| # | Fix | Indsats | Risiko | Anbefaling |
|---|-----|---------|--------|------------|
| 4 | Begræns alle_værdier | 10 min | ⭐⭐ | Gør det snart |
| 5 | Relevans-scoring | 30 min | ⭐⭐ | Nice to have |
| 6 | Fjern break i søgning | 15 min | ⭐⭐⭐ | Kombiner med #5 |
| 7 | Input-validering | 20 min | ⭐⭐⭐ | Later |
