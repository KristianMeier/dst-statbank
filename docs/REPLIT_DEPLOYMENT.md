# Replit Deployment Guide

Sådan deployer du DST Statistik Agent på Replit.

---

## Replit-specifikke filer

| Fil | Formål |
|-----|--------|
| `.replit` | Fortæller Replit hvordan den kører projektet |
| `replit.nix` | System-dependencies (Python version) |

`main.py` er hovedindgangen og læser PORT fra environment variable, så den virker på Replit.

---

## Trin-for-trin

### Step 1: Opret Repl

1. Gå til [replit.com](https://replit.com) og log ind
2. Klik **"Create Repl"**
3. Vælg **"Import from GitHub"** (hvis du har et repo)
   - Eller: **"Upload folder"** og upload zip-filen

### Step 2: Tilføj API-nøgle som Secret

**Vigtigt:** Læg ALDRIG din API-nøgle i koden!

1. Klik **"Tools"** i venstre side (eller find "Secrets")
2. Klik **"Secrets"**
3. Tilføj ny secret:
   - **Key:** `ANTHROPIC_API_KEY`
   - **Value:** din-api-nøgle-her
4. Klik **"Add Secret"**

### Step 3: Kør projektet

1. Klik den grønne **"Run"** knap
2. Vent 1-2 minutter (første gang installeres packages)
3. Et preview-vindue åbner med din webapp

### Step 4: Del linket

- Linket står øverst i preview-vinduet
- Format: `https://dit-projekt.dit-brugernavn.repl.co`
- Del dette link med dem der skal se demoen

---

## Fejlfinding

### "Module not found" fejl

Kør dette i Replit's Shell-tab:

```bash
pip install -r requirements.txt
```

### Webapp starter ikke

Tjek at:
1. `ANTHROPIC_API_KEY` secret er tilføjet
2. Secrets er stavet korrekt (ANTHROPIC_API_KEY, ikke anthropic_api_key)

### "Port already in use"

Stop den kørende process og tryk Run igen.

---

## Filstruktur Replit forventer

```
dst-statistik/
├── .replit              ← Konfiguration (run command)
├── replit.nix           ← System dependencies
├── requirements.txt     ← Python packages
└── src/
    ├── main.py          ← Hovedindgang (kører FastAPI server)
    ├── backend.py       ← API routes (/chat, /chat/stream)
    ├── agent.py         ← Agent-logik
    ├── tools.py         ← Tools (DST API kald)
    ├── config.py        ← Konfiguration
    └── static/
        ├── index.html
        ├── style.css
        └── app.js
```

---

## Alternativ: Lokal udvikling

Hvis du vil køre lokalt i stedet:

```bash
# Installer dependencies
pip install -r requirements.txt

# Sæt API-nøgle
export ANTHROPIC_API_KEY="din-nøgle"

# Kør webapp
cd src
python main.py

# Eller med auto-reload til udvikling:
uvicorn main:app --reload

# Åbn http://localhost:8080
```
