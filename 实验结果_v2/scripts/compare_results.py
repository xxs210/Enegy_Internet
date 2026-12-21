import json
import os

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

kmeans = {
    "method": "K-means",
    "lcc": 6251355.71,
    "weighted_ler": 0.003482,
    "per_day_ler": {0: 0.012619, 1: 0.0, 2: 0.0},
    "weights": {0: 0.276, 1: 0.392, 2: 0.332},
    "e_cap": {"LFP_Battery": 3061.82, "VRB_Battery": 183.87, "H2_FuelCell": 30.21, "Supercapacitor": 1.68, "Flywheel": 1.10},
    "p_cap": {"LFP_Battery": 302.95, "VRB_Battery": 36.77, "H2_FuelCell": 3.02, "Supercapacitor": 13.85, "Flywheel": 5.49},
    "cost_breakdown": {"investment": 3734964, "om": 26152, "replacement": 2883887, "residual": 399178, "running": 5530},
    "num_typical_days": 3,
    "total_time": 1066.8,
}

hierarchical = {
    "method": "Hierarchical",
    "lcc": 4871237.22,
    "weighted_ler": 0.009622,
    "per_day_ler": {0: 0.032485, 1: 0.0, 2: 0.0},
    "weights": {0: 0.296, 1: 0.003, 2: 0.701},
    "e_cap": {"LFP_Battery": 3068.75, "VRB_Battery": 0.0, "H2_FuelCell": 0.46, "Supercapacitor": 0.89, "Flywheel": 6.56},
    "p_cap": {"LFP_Battery": 141.79, "VRB_Battery": 0.0, "H2_FuelCell": 0.05, "Supercapacitor": 8.91, "Flywheel": 32.80},
    "cost_breakdown": {"investment": 2842985, "om": 22470, "replacement": 2269849, "residual": 279348, "running": 15282},
    "num_typical_days": 3,
    "total_time": 1307.6,
}

dbscan = {
    "method": "DBSCAN",
    "lcc": 8761146.28,
    "weighted_ler": 0.007051,
    "per_day_ler": {0: 0.457514, 1: 0.309999, 2: 0.118574, 3: 0.0},
    "weights": {0: 0.008, 1: 0.008, 2: 0.008, 3: 0.976},
    "e_cap": {"LFP_Battery": 2351.49, "VRB_Battery": 12.52, "H2_FuelCell": 459.11, "Supercapacitor": 21.95, "Flywheel": 0.81},
    "p_cap": {"LFP_Battery": 692.68, "VRB_Battery": 2.50, "H2_FuelCell": 45.91, "Supercapacitor": 116.37, "Flywheel": 4.04},
    "cost_breakdown": {"investment": 5298528, "om": 34192, "replacement": 3791427, "residual": 374246, "running": 11246},
    "num_typical_days": 4,
    "total_time": 616.5,
}

all_results = [kmeans, hierarchical, dbscan]

ESS_TYPES = {
    "LFP_Battery": "磷酸铁锂电池",
    "VRB_Battery": "全钒液流电池",
    "H2_FuelCell": "氢燃料电池",
    "Supercapacitor": "超级电容",
    "Flywheel": "飞轮储能"
}
ESS_TYPE_LIST = list(ESS_TYPES.keys())

print("=" * 80)
print("  三种聚类方法优化结果综合对比")
print("=" * 80)

print(f"\n{'指标':<20} {'K-means':>16} {'Hierarchical':>16} {'DBSCAN':>16}")
print("-" * 72)
print(f"{'LCC(元)':<20} {kmeans['lcc']:>16,.2f} {hierarchical['lcc']:>16,.2f} {dbscan['lcc']:>16,.2f}")
print(f"{'加权LER(%)':<20} {kmeans['weighted_ler']*100:>15.4f}% {hierarchical['weighted_ler']*100:>15.4f}% {dbscan['weighted_ler']*100:>15.4f}%")
print(f"{'典型日数量':<20} {kmeans['num_typical_days']:>16d} {hierarchical['num_typical_days']:>16d} {dbscan['num_typical_days']:>16d}")

print(f"\n{'成本分解(元)':<20} {'K-means':>16} {'Hierarchical':>16} {'DBSCAN':>16}")
print("-" * 72)
for key in ["investment", "om", "replacement", "residual", "running"]:
    labels = {"investment": "投资成本", "om": "运维成本", "replacement": "更换成本", "residual": "残值回收", "running": "运行成本"}
    print(f"{labels[key]:<20} {kmeans['cost_breakdown'][key]:>16,.0f} {hierarchical['cost_breakdown'][key]:>16,.0f} {dbscan['cost_breakdown'][key]:>16,.0f}")

print(f"\n{'储能容量(kWh)':<20} {'K-means':>16} {'Hierarchical':>16} {'DBSCAN':>16}")
print("-" * 72)
for ess in ESS_TYPE_LIST:
    print(f"{ESS_TYPES[ess]:<18} {kmeans['e_cap'][ess]:>16.2f} {hierarchical['e_cap'][ess]:>16.2f} {dbscan['e_cap'][ess]:>16.2f}")

print(f"\n{'储能功率(kW)':<20} {'K-means':>16} {'Hierarchical':>16} {'DBSCAN':>16}")
print("-" * 72)
for ess in ESS_TYPE_LIST:
    print(f"{ESS_TYPES[ess]:<18} {kmeans['p_cap'][ess]:>16.2f} {hierarchical['p_cap'][ess]:>16.2f} {dbscan['p_cap'][ess]:>16.2f}")

print(f"\n{'C-rate':<20} {'K-means':>16} {'Hierarchical':>16} {'DBSCAN':>16}")
print("-" * 72)
for ess in ESS_TYPE_LIST:
    km_c = kmeans['p_cap'][ess] / kmeans['e_cap'][ess] if kmeans['e_cap'][ess] > 0 else 0
    hi_c = hierarchical['p_cap'][ess] / hierarchical['e_cap'][ess] if hierarchical['e_cap'][ess] > 0 else 0
    db_c = dbscan['p_cap'][ess] / dbscan['e_cap'][ess] if dbscan['e_cap'][ess] > 0 else 0
    print(f"{ESS_TYPES[ess]:<18} {km_c:>16.3f} {hi_c:>16.3f} {db_c:>16.3f}")

print(f"\n{'各典型日LER(%)':<20}")
print("-" * 72)
for r in all_results:
    lers = [f"日{td}:{ler*100:.2f}%(w={r['weights'].get(td,0):.3f})" for td, ler in r['per_day_ler'].items()]
    print(f"{r['method']:<20} {' | '.join(lers)}")

print(f"\n{'关键分析':}")
print("-" * 72)
print(f"1. LCC对比: Hierarchical最低({hierarchical['lcc']/1e6:.2f}M) < K-means({kmeans['lcc']/1e6:.2f}M) < DBSCAN({dbscan['lcc']/1e6:.2f}M)")
print(f"2. 加权LER: K-means最低({kmeans['weighted_ler']*100:.2f}%) < DBSCAN({dbscan['weighted_ler']*100:.2f}%) < Hierarchical({hierarchical['weighted_ler']*100:.2f}%)")
print(f"3. DBSCAN极端日LER极高(日0:45.75%, 日1:31.00%), 但权重极低(0.8%),加权后LER不高")
print(f"4. Hierarchical权重极度集中(日2:70.1%), 低光伏日(日0)LER=3.25%但权重仅29.6%")
print(f"5. K-means权重最均衡, 各日LER分布最均匀")
print(f"6. DBSCAN投资成本最高({dbscan['cost_breakdown']['investment']/1e6:.2f}M), 因需应对极端天气场景")

comparison = {"methods": all_results}
with open(os.path.join(OUTPUT_DIR, "comparison_results.json"), "w", encoding="utf-8") as f:
    json.dump(comparison, f, indent=2, ensure_ascii=False, default=str)
print(f"\n对比结果已保存: comparison_results.json")
