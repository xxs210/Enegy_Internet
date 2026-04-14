import subprocess, sys, os, time, json, traceback

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = OUTPUT_DIR

with open(os.path.join(DATA_DIR, "clustering_weights.json"), "r") as f:
    weights_data = json.load(f)

methods = [
    {"name": "K-means", "key": "kmeans"},
    {"name": "Hierarchical", "key": "hierarchical"},
    {"name": "DBSCAN", "key": "dbscan"},
]
carbon_budgets = [800, 500, 300]

log_file = os.path.join(OUTPUT_DIR, "phase2_progress.txt")

def log(msg):
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(msg + "\n")
    print(msg)

log(f"Phase2 CB scenarios start: {time.strftime('%Y-%m-%d %H:%M:%S')}")

for cb in carbon_budgets:
    cb_label = f"CB={cb:.0f}"
    for method_info in methods:
        method_dir = os.path.join(OUTPUT_DIR, method_info["name"])
        suffix = f"_cb{cb:.0f}"
        result_file = os.path.join(method_dir, f"phase2_results{suffix}.txt")

        if os.path.exists(result_file):
            log(f"[SKIP] {method_info['name']} + {cb_label} already completed")
            continue

        pv_csv = os.path.join(DATA_DIR, f"typical_pv_{method_info['key']}.csv")
        load_csv = os.path.join(DATA_DIR, f"typical_load_{method_info['key']}.csv")
        if not os.path.exists(pv_csv):
            log(f"Skip {method_info['name']}: data file not found")
            continue

        log(f"Starting {method_info['name']} + {cb_label}...")
        t0 = time.time()

        script = f"""
import sys, os, json, traceback
sys.path.insert(0, r'{OUTPUT_DIR}')
os.chdir(r'{OUTPUT_DIR}')
from bilevel_solver_v3_carbon import run_optimization

with open(r'{os.path.join(DATA_DIR, "clustering_weights.json")}', 'r') as f:
    weights_data = json.load(f)
weights = {{int(k): v for k, v in weights_data["{method_info['key']}"].items()}}

try:
    result = run_optimization(
        method_name="{method_info['name']}",
        pv_csv=r'{pv_csv}',
        load_csv=r'{load_csv}',
        weights=weights,
        output_dir=r'{OUTPUT_DIR}',
        population_size=20,
        generations=20,
        carbon_budget_daily={cb},
    )
    lcc = result['lcc']
    ler = result['weighted_ler'] * 100
    print(f"DONE: LCC={{lcc:,.2f}}, LER={{ler:.4f}}%")
except Exception as e:
    traceback.print_exc()
    print(f"FAILED: {{e}}")
"""

        script_file = os.path.join(OUTPUT_DIR, f"_run_cb{cb}_{method_info['key']}.py")
        with open(script_file, "w", encoding="utf-8") as f:
            f.write(script)

        try:
            proc = subprocess.run(
                [sys.executable, "-u", script_file],
                capture_output=True, text=True, timeout=3600,
                cwd=OUTPUT_DIR,
            )
            elapsed = time.time() - t0
            stdout = proc.stdout.strip()
            stderr = proc.stderr.strip()

            if proc.returncode == 0 and "DONE" in stdout:
                log(f"Done {method_info['name']} + {cb_label}: {stdout.split('DONE:')[-1].strip()}, Time={elapsed:.1f}s")
            else:
                log(f"[ERROR] {method_info['name']} + {cb_label} failed (rc={proc.returncode})")
                if stderr:
                    last_lines = stderr.strip().split('\n')[-5:]
                    for line in last_lines:
                        log(f"  stderr: {line}")
                if stdout:
                    last_lines = stdout.strip().split('\n')[-3:]
                    for line in last_lines:
                        log(f"  stdout: {line}")
        except subprocess.TimeoutExpired:
            log(f"[TIMEOUT] {method_info['name']} + {cb_label} exceeded 3600s")
        except Exception as e:
            log(f"[EXCEPTION] {method_info['name']} + {cb_label}: {e}")

        try:
            os.remove(script_file)
        except:
            pass

log(f"\nPhase2 CB scenarios end: {time.strftime('%Y-%m-%d %H:%M:%S')}")

all_results = []
for cb in carbon_budgets:
    for method_info in methods:
        method_dir = os.path.join(OUTPUT_DIR, method_info["name"])
        suffix = f"_cb{cb:.0f}"
        result_file = os.path.join(method_dir, f"phase2_results{suffix}.txt")
        if os.path.exists(result_file):
            all_results.append(f"  {method_info['name']} + CB={cb:.0f}: COMPLETED")
        else:
            all_results.append(f"  {method_info['name']} + CB={cb:.0f}: MISSING")

log("\nCompletion status:")
for r in all_results:
    log(r)
