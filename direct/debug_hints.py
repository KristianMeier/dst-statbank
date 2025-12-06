"""Debug hint matching"""
import json

# Load hints
with open('tabel_hints.json', 'r', encoding='utf-8') as f:
    hints = json.load(f)

test_cases = ['BNP', 'ØMU', 'DSB', 'sundhed', 'sygdom', 'affald']

for soegeord in test_cases:
    soegeord_lower = soegeord.lower().strip()
    soegeord_list = soegeord_lower.split()
    
    print(f"\n=== {soegeord} ===")
    print(f"soegeord_lower: '{soegeord_lower}'")
    print(f"soegeord_list: {soegeord_list}")
    
    matched = []
    for hint_key, tabel_ids in hints.get("søgetips", {}).items():
        # NY logik
        if hint_key == soegeord_lower or hint_key in soegeord_list:
            matched.append((hint_key, tabel_ids))
    
    if matched:
        print(f"Matches: {matched}")
    else:
        print("Ingen matches!")
        # Tjek om hint_key findes
        if soegeord_lower in hints.get("søgetips", {}):
            print(f"  -> Men '{soegeord_lower}' ER i hints!")
