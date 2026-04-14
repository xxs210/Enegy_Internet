import os, json

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

methods = ["K-means", "Hierarchical", "DBSCAN"]
algorithms = ["ga", "pso", "de"]

results = []

for method in methods:
    for algo in algorithms:
        result_file = os.path.join(OUTPUT_DIR, method, f"phase4_{algo}_results.txt")
        if not os.path.exists(result_file):
            print(f"[MISSING] {method}+{algo.upper()}: {result_file}")
            continue

        with open(result_file, "r", encoding="utf-8") as f:
            content = f.read()

        entry = {"algorithm": algo.upper(), "method": method, "e_cap": {}, "p_cap": {}}

        in_ess_table = False
        for line in content.split("\n"):
            line_stripped = line.strip()
            if line_stripped.startswith("ESS") and "E(kWh)" in line_stripped:
                in_ess_table = True
                continue
            if line_stripped.startswith("---"):
                continue
            if line_stripped.startswith("Lifespan") or line_stripped.startswith("Convergence"):
                in_ess_table = False
            if not in_ess_table:
                if line_stripped.startswith("LCC:"):
                    entry["lcc"] = float(line_stripped.split(":")[1].replace(",", "").strip())
                elif line_stripped.startswith("LER:"):
                    entry["ler"] = float(line_stripped.replace("%", "").split(":")[1].strip())
                elif line_stripped.startswith("Grid") and "kW" in line_stripped:
                    entry["grid"] = float(line_stripped.replace("kW", "").split(":")[1].strip())
                elif line_stripped.startswith("Time:"):
                    time_str = line_stripped.split(":")[1].strip()
                    entry["time_s"] = float(time_str.split("s")[0].strip())
                continue

            parts = line_stripped.split()
            if len(parts) < 2:
                continue
            ess_name = parts[0]
            if ess_name in ["LFP_Battery", "VRB_Battery", "H2_FuelCell", "Supercapacitor", "Flywheel"]:
                if len(parts) >= 3:
                    try:
                        entry["e_cap"][ess_name] = float(parts[-2])
                        entry["p_cap"][ess_name] = float(parts[-1])
                    except ValueError:
                        pass
            elif ess_name == "Grid":
                try:
                    entry["grid"] = float(parts[-1])
                except ValueError:
                    pass

        results.append(entry)

print("=" * 90)
print("  Phase 4 - Algorithm Comparison Summary: GA vs PSO vs DE")
print("  (Battery Aging + Carbon Budget=500kgCO2/day + Grid Interaction)")
print("=" * 90)

print(f"\n{'Algorithm':<10} {'Method':<14} {'LCC(万元)':>12} {'LER(%)':>10} {'Grid(kW)':>10} {'Time(min)':>10}")
print("-" * 68)
for r in sorted(results, key=lambda x: (x["method"], x["lcc"])):
    lcc_wan = r["lcc"] / 10000
    print(f"{r['algorithm']:<10} {r['method']:<14} {lcc_wan:>12,.2f} "
          f"{r.get('ler', 0):>10.4f} {r.get('grid', 0):>10.1f} "
          f"{r.get('time_s', 0)/60:>10.1f}")

print(f"\n{'='*90}")
print("  Per-Method Analysis")
print(f"{'='*90}")

for method in methods:
    method_results = [r for r in results if r["method"] == method]
    if not method_results:
        continue

    best = min(method_results, key=lambda x: x["lcc"])
    worst = max(method_results, key=lambda x: x["lcc"])
    fastest = min(method_results, key=lambda x: x.get("time_s", 1e10))

    print(f"\n  [{method}]")
    print(f"    Best LCC:  {best['algorithm']} ({best['lcc']/10000:,.2f}万元)")
    print(f"    Worst LCC: {worst['algorithm']} ({worst['lcc']/10000:,.2f}万元)")
    print(f"    Fastest:   {fastest['algorithm']} ({fastest.get('time_s',0)/60:.1f}min)")
    print(f"    Gap:       {(worst['lcc']-best['lcc'])/best['lcc']*100:.1f}%")

    print(f"\n    {'Algo':<6} {'LFP_E':>8} {'LFP_P':>8} {'VRB_E':>8} {'H2_E':>8} {'Grid':>8}")
    print(f"    {'-'*50}")
    for r in sorted(method_results, key=lambda x: x["lcc"]):
        lfp_e = r["e_cap"].get("LFP_Battery", 0)
        lfp_p = r["p_cap"].get("LFP_Battery", 0)
        vrb_e = r["e_cap"].get("VRB_Battery", 0)
        h2_e = r["e_cap"].get("H2_FuelCell", 0)
        grid = r.get("grid", 0)
        print(f"    {r['algorithm']:<6} {lfp_e:>8.1f} {lfp_p:>8.1f} {vrb_e:>8.1f} {h2_e:>8.1f} {grid:>8.1f}")

print(f"\n{'='*90}")
print("  Overall Analysis")
print(f"{'='*90}")

overall_best = min(results, key=lambda x: x["lcc"])
overall_worst = max(results, key=lambda x: x["lcc"])
print(f"\n  Overall Best:  {overall_best['algorithm']}+{overall_best['method']} "
      f"(LCC={overall_best['lcc']/10000:,.2f}万元)")
print(f"  Overall Worst: {overall_worst['algorithm']}+{overall_worst['method']} "
      f"(LCC={overall_worst['lcc']/10000:,.2f}万元)")

algo_stats = {}
for r in results:
    algo = r["algorithm"]
    if algo not in algo_stats:
        algo_stats[algo] = {"lcc_list": [], "time_list": []}
    algo_stats[algo]["lcc_list"].append(r["lcc"])
    algo_stats[algo]["time_list"].append(r.get("time_s", 0))

print(f"\n  Algorithm Average Performance:")
print(f"  {'Algorithm':<10} {'Avg LCC(万元)':>14} {'Min LCC(万元)':>14} {'Avg Time(min)':>14}")
print(f"  {'-'*54}")
for algo in ["GA", "PSO", "DE"]:
    stats = algo_stats.get(algo, {})
    lcc_list = stats.get("lcc_list", [])
    time_list = stats.get("time_list", [])
    if lcc_list:
        avg_lcc = sum(lcc_list) / len(lcc_list)
        min_lcc = min(lcc_list)
        avg_time = sum(time_list) / len(time_list) / 60
        print(f"  {algo:<10} {avg_lcc/10000:>14,.2f} {min_lcc/10000:>14,.2f} {avg_time:>14.1f}")

comparison = {
    "phase": "4_algorithm_comparison",
    "description": "GA vs PSO vs DE with Battery Aging + Carbon Budget + Grid Interaction",
    "params": {"population_size": 30, "generations": 25, "carbon_budget_daily": 500, "use_dynamic_lifespan": True},
    "results": results
}

with open(os.path.join(OUTPUT_DIR, "phase4_comparison.json"), "w", encoding="utf-8") as f:
    json.dump(comparison, f, indent=2, ensure_ascii=False, default=str)

print(f"\nSaved: phase4_comparison.json")
