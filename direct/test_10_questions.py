"""Test 10 forskellige spørgsmål til DST Statistik Agent."""
from agent import StatistikAgent
import time

agent = StatistikAgent()

# Spørgsmål som DST-kollegaer ville stille
test_spoergsmaal = [
    "Hvad er fertilitetsraten i Danmark de seneste 5 år?",
    "Sammenlign befolkningstallet i Region Hovedstaden og Region Midtjylland",
    "Hvad er handelsbalancen med Tyskland?",
    "Hvor mange er på dagpenge i Nordjylland?",
    "Hvad er den procentvise ændring i huspriser det seneste år?",
    "Hvor mange indvandrer fra Ukraine bor i Danmark?",
    "Hvad er CO2-udledningen fra transportsektoren?",
    "Hvor mange studerer på universiteterne?",
    "Hvad er medianalderen i Danmark?",
    "Hvor stor er statsgælden?",
]

print("="*70)
print("TEST AF DST STATISTIK AGENT - 10 SPØRGSMÅL")
print("="*70)

resultater = []

for i, sp in enumerate(test_spoergsmaal, 1):
    print(f"\n{'='*70}")
    print(f"TEST {i}/10: {sp}")
    print("="*70)
    
    start = time.time()
    try:
        r = agent.kør(sp, verbose=True)
        tid = time.time() - start
        
        # Tjek om svaret er godt
        svar = r["svar"]
        har_tal = any(char.isdigit() for char in svar)
        har_kilde = "tabel" in svar.lower() or "kilde" in svar.lower()
        
        status = "✅" if har_tal and har_kilde else "⚠️" if har_tal else "❌"
        
        print(f"\n--- SVAR ({tid:.1f}s, {r['iterationer']} iter, {r['tokens']['total']} tokens) ---")
        print(svar[:400] + "..." if len(svar) > 400 else svar)
        
        resultater.append({
            "spørgsmål": sp,
            "status": status,
            "tid": tid,
            "iterationer": r["iterationer"],
            "tokens": r["tokens"]["total"],
            "pris": r["pris_dkk"]
        })
        
    except Exception as e:
        print(f"FEJL: {e}")
        resultater.append({
            "spørgsmål": sp,
            "status": "❌",
            "tid": 0,
            "iterationer": 0,
            "tokens": 0,
            "pris": 0
        })

# Opsummering
print("\n" + "="*70)
print("OPSUMMERING")
print("="*70)

total_tid = sum(r["tid"] for r in resultater)
total_tokens = sum(r["tokens"] for r in resultater)
total_pris = sum(r["pris"] for r in resultater)

for r in resultater:
    print(f"{r['status']} {r['spørgsmål'][:40]:<40} | {r['tid']:.1f}s | {r['iterationer']} iter | {r['pris']:.3f} kr")

print(f"\nTotal tid: {total_tid:.1f}s")
print(f"Total tokens: {total_tokens:,}")
print(f"Total pris: {total_pris:.2f} kr")
print(f"Succesrate: {sum(1 for r in resultater if r['status']=='✅')}/10")
