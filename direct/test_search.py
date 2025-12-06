"""Test lokal søgning."""
from tools import soeg_tabeller
import time

# Test 1: Kriminalitet
t = time.time()
r = soeg_tabeller("kriminalitet")
print(f"Søgning 'kriminalitet': {time.time()-t:.3f}s")
print(f"Fundet: {r.get('antal', 0)} tabeller af {r.get('total_tabeller', '?')}")
for tab in r.get("tabeller", [])[:5]:
    print(f"  {tab['id']}: {tab['navn']}")

print()

# Test 2: Biler
t = time.time()
r = soeg_tabeller("biler")
print(f"Søgning 'biler': {time.time()-t:.3f}s")
print(f"Fundet: {r.get('antal', 0)} tabeller")
for tab in r.get("tabeller", [])[:5]:
    print(f"  {tab['id']}: {tab['navn']}")

print()

# Test 3: Hunde (burde ikke finde noget)
t = time.time()
r = soeg_tabeller("hunde")
print(f"Søgning 'hunde': {time.time()-t:.3f}s")
print(f"Status: {r.get('status')}, Besked: {r.get('besked', 'Fundet ' + str(r.get('antal', 0)))}")
