# Direct Agent

Agent der kalder Danmarks Statistik API via tools.py.

---

## Filer

```
direct/
├── tools.py    ← Tools der kalder Danmarks Statistik API
└── agent.py    ← Agent der bruger Claude + tools
```

---

## Kør standalone

```bash
python agent.py
```

---

## Brug via webapp

Webappen i `webapp/` bruger denne agent automatisk.
