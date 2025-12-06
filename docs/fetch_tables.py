"""Hent alle tabeller fra Danmarks Statistik API."""
import httpx
import json

print('Henter tabeller fra Danmarks Statistik API...')
response = httpx.post('https://api.statbank.dk/v1/tables', json={'lang': 'da', 'format': 'JSON'}, timeout=60)
tabeller = response.json()
print(f'Hentet {len(tabeller)} tabeller!')

# Gem til fil
with open('tabeller_statbank.json', 'w', encoding='utf-8') as f:
    json.dump(tabeller, f, indent=3, ensure_ascii=False)
print('Gemt til tabeller_statbank.json')

# Vis eksempler
print()
for t in tabeller[:10]:
    print(f"{t['id']}: {t['text']}")
