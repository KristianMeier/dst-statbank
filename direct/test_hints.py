"""Test at hints virker."""
from tools import soeg_tabeller

# Test 1: Løn
print("Søgning 'løn':")
r = soeg_tabeller("løn")
for t in r.get("tabeller", [])[:8]:
    prefix = "[ANBEFALET] " if t.get("anbefalet") else ""
    print(f"  {prefix}{t['id']}: {t['navn']}")

print()

# Test 2: Kræft
print("Søgning 'kræft':")
r = soeg_tabeller("kræft")
for t in r.get("tabeller", [])[:8]:
    prefix = "[ANBEFALET] " if t.get("anbefalet") else ""
    print(f"  {prefix}{t['id']}: {t['navn']}")

print()

# Test 3: Gennemsnitsløn
print("Søgning 'gennemsnitsløn':")
r = soeg_tabeller("gennemsnitsløn")
for t in r.get("tabeller", [])[:5]:
    prefix = "[ANBEFALET] " if t.get("anbefalet") else ""
    print(f"  {prefix}{t['id']}: {t['navn']}")
