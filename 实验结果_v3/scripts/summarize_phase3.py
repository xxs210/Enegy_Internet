import json, os

OUTPUT_DIR = r"d:\能源互联网综合实验\实验结果_v3"

scenarios = [
    ("K-means", "Fixed", "K-means/results_phase3_fixed_cb500.txt"),
    ("K-means", "Dynamic", "K-means/results_phase3_dynamic_cb500.txt"),
    ("Hierarchical", "Fixed", "Hierarchical/results_phase3_fixed_cb500.txt"),
    ("Hierarchical", "Dynamic", "Hierarchical/results_phase3_dynamic_cb500.txt"),
    ("DBSCAN", "Fixed", "DBSCAN/results_phase3_fixed_cb500.txt"),
    ("DBSCAN", "Dynamic", "DBSCAN/results_phase3_dynamic_cb500.txt"),
]

results = []
for method, aging, filepath in scenarios:
    full_path = os.path.join(OUTPUT_DIR, filepath)
    if not os.path.exists(full_path):
        print(f"MISSING: {filepath}")
        continue

    with open(full_path, "r", encoding="utf-8") as f:
        content = f.read()

    data = {"method": method, "aging": aging}

    for line in content.split("\n"):
        line = line.strip()
        if line.startswith("Best LCC:"):
            data["lcc"] = float(line.split(":")[1].replace(",", "").strip())
        elif line.startswith("Weighted LER:"):
            data["ler"] = float(line.split(":")[1].replace("%", "").strip())
        elif line.startswith("Grid Max:"):
            data["grid_max"] = float(line.split(":")[1].replace("kW", "").strip())
        elif line.startswith("Annual Carbon:"):
            data["annual_carbon"] = float(line.split(":")[1].replace("tCO2", "").strip())
        elif line.startswith("Investment:"):
            data["investment"] = float(line.split(":")[1].replace(",", "").strip())
        elif line.startswith("Replacement:"):
            data["replacement"] = float(line.split(":")[1].replace(",", "").strip())
        elif line.startswith("  LFP:"):
            parts = line.split("Life=")[1].split(",")
            data["lfp_life"] = float(parts[0].replace("yr", ""))
            data["lfp_repl"] = int(parts[1].split("Repl=")[1].strip())

    results.append(data)

print("=" * 90)
print("  Phase 3 - Battery Aging: Fixed vs Dynamic Lifespan Comparison (CB=500 kgCO2/day)")
print("=" * 90)

print(f"\n{'Aging':<10} {'Method':<14} {'LCC':>14} {'LER':>10} {'Grid(kW)':>10} {'CO2(t/yr)':>10} {'LFP_life':>10} {'LFP_repl':>10}")
print("-" * 90)
for r in results:
    print(f"{r['aging']:<10} {r['method']:<14} {r['lcc']:>14,.0f} {r['ler']:>9.4f}% "
          f"{r.get('grid_max', 0):>10.1f} {r.get('annual_carbon', 0):>10.1f} "
          f"{r.get('lfp_life', 0):>10.1f} {r.get('lfp_repl', 0):>10}")

print(f"\n{'Aging':<10} {'Method':<14} {'Investment':>14} {'Replacement':>14} {'LCC_diff':>14}")
print("-" * 68)
for r in results:
    print(f"{r['aging']:<10} {r['method']:<14} {r.get('investment', 0):>14,.0f} "
          f"{r.get('replacement', 0):>14,.0f} {r.get('lcc', 0):>14,.0f}")

print(f"\n--- Key Findings ---")
for method in ["K-means", "Hierarchical", "DBSCAN"]:
    fixed = [r for r in results if r["method"] == method and r["aging"] == "Fixed"]
    dynamic = [r for r in results if r["method"] == method and r["aging"] == "Dynamic"]
    if fixed and dynamic:
        f, d = fixed[0], dynamic[0]
        lcc_diff = d["lcc"] - f["lcc"]
        lcc_pct = lcc_diff / f["lcc"] * 100
        repl_diff = d.get("lfp_repl", 0) - f.get("lfp_repl", 0)
        print(f"  {method}: Dynamic LCC {'+' if lcc_diff > 0 else ''}{lcc_diff:,.0f} ({lcc_pct:+.1f}%), "
              f"LFP Repl: Fixed={f.get('lfp_repl', '?')} → Dynamic={d.get('lfp_repl', '?')}")

comparison = {"phase": "3_battery_aging_cb500", "scenarios": results}
with open(os.path.join(OUTPUT_DIR, "phase3_comparison.json"), "w", encoding="utf-8") as f:
    json.dump(comparison, f, indent=2, ensure_ascii=False, default=str)
print(f"\nSaved: phase3_comparison.json")
