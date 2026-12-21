#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多目标优化 - 单聚类方法（稳定版本）
直接调用 bilevel_solver_v3_aging.run_optimization
"""

import json
import sys
import time
import argparse
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))


def load_clustering_weights():
    with open("clustering_weights.json", "r") as f:
        return json.load(f)


def run_single_clustering(clustering_name):
    clustering_configs = {
        "Hierarchical": {
            "pv": "typical_pv_hierarchical.csv",
            "load": "typical_load_hierarchical.csv",
            "key": "hierarchical"
        },
        "K-means": {
            "pv": "typical_pv_kmeans.csv",
            "load": "typical_load_kmeans.csv",
            "key": "kmeans"
        },
        "DBSCAN": {
            "pv": "typical_pv_dbscan.csv",
            "load": "typical_load_dbscan.csv",
            "key": "dbscan"
        }
    }

    if clustering_name not in clustering_configs:
        print(f"Error: unknown clustering '{clustering_name}'")
        return False

    cfg = clustering_configs[clustering_name]
    weights_data = load_clustering_weights()
    weights = {int(k): v for k, v in weights_data[cfg["key"]].items()}

    print("=" * 70)
    print(f"Single-Objective Optimization: {clustering_name}")
    print("=" * 70)
    print(f"Start: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"PV: {cfg['pv']}")
    print(f"Load: {cfg['load']}")
    print(f"Weights: {weights}")

    from bilevel_solver_v3_aging import run_optimization

    output_dir = f"results_mo_{clustering_name.lower()}"

    start_time = time.time()
    result = run_optimization(
        method_name=clustering_name,
        pv_csv=cfg["pv"],
        load_csv=cfg["load"],
        weights=weights,
        output_dir=output_dir,
        population_size=30,
        generations=25,
        carbon_budget_daily=500,
        use_dynamic_lifespan=True
    )
    runtime = time.time() - start_time

    print("\n" + "=" * 70)
    print("Optimization Complete!")
    print("=" * 70)
    print(f"Runtime: {runtime:.1f}s ({runtime/60:.1f}min)")
    print(f"LCC: {result['lcc']:,.2f}")
    print(f"LER: {result['weighted_ler']:.6f}")

    ess_config = result.get('ess_config', {})
    print("\nOptimal Configuration:")
    for ess, config in ess_config.items():
        print(f"  {ess}: E={config.get('energy_capacity_kwh', 0):.1f}kWh, P={config.get('power_capacity_kw', 0):.1f}kW")
    print(f"  Grid: {result.get('grid_capacity_kw', 0):.1f}kW")

    result['runtime'] = runtime
    result['timestamp'] = datetime.now().isoformat()

    out_file = f"{output_dir}/mo_result.json"
    with open(out_file, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nResult saved: {out_file}")
    print(f"End: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('clustering', type=str,
                        choices=['Hierarchical', 'K-means', 'DBSCAN'])
    args = parser.parse_args()
    success = run_single_clustering(args.clustering)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
