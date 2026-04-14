import pandas as pd
import numpy as np

pv = pd.read_csv("d:/能源互联网综合实验/typical_pv_data.csv")
ld = pd.read_csv("d:/能源互联网综合实验/typical_load_data.csv")

print("=== 当前3个典型日对LER的敏感性分析 ===")
print()

for td in range(3):
    pv_vals = pv.values[td]
    ld_vals = ld.values[td]
    total_load = sum(ld_vals * 0.25)
    total_pv = sum(max(0, p) * 0.25 for p in pv_vals)
    deficit = total_load - total_pv
    print(f"  典型日{td}: 负载={total_load:.1f}kWh, 光伏={total_pv:.1f}kWh, 缺口={deficit:.1f}kWh")

print()
print("=== 权重敏感性分析 ===")
print("当前权重: {0: 0.3, 1: 0.4, 2: 0.3}")
print()

ler_td2 = 0.033301
weights_list = [
    (0.30, 0.40, 0.30),
    (0.25, 0.45, 0.30),
    (0.35, 0.35, 0.30),
    (0.20, 0.50, 0.30),
    (0.30, 0.35, 0.35),
    (0.30, 0.45, 0.25),
]

for w0, w1, w2 in weights_list:
    weighted_ler = w2 * ler_td2
    status = "OK" if weighted_ler <= 0.01 else "FAIL"
    print(f"  权重: TD0={w0}, TD1={w1}, TD2={w2} => 加权LER={weighted_ler*100:.4f}%  [{status}]")

print()
print("=== 如果增加第4个典型日(极端低光伏日) ===")
print("假设新增典型日3: 光伏仅为200kWh, LER=5%, 权重=0.1")
print("重新分配权重: {0:0.25, 1:0.35, 2:0.30, 3:0.10}")
ler_td3 = 0.05
new_weighted = 0.30 * ler_td2 + 0.10 * ler_td3
print(f"新加权LER = 0.30*{ler_td2:.4f} + 0.10*{ler_td3:.4f} = {new_weighted*100:.4f}%")
if new_weighted > 0.01:
    print(f"LER从0.999%变为{new_weighted*100:.4f}%, 不满足1%约束!")
    print(f"这意味着需要更多储能来满足约束, LCC会增加")
else:
    print(f"LER从0.999%变为{new_weighted*100:.4f}%, 仍满足1%约束")

print()
print("=== 聚类方法对典型日的影响 ===")
print("K-means: 倾向生成'平均'典型日, 极端场景被压缩")
print("  - 当前典型日2(低光伏)的光伏=434kWh, 可能并非全年最低")
print("  - K-means用质心代表簇, 质心往往偏向均值")
print()
print("层次聚类: 可保留极端场景的层次结构")
print("  - 可能识别出光伏<200kWh的极端日")
print("  - LER约束会更严格, 需要更多储能")
print()
print("DBSCAN: 基于密度, 可识别离群点为独立场景")
print("  - 极端低光伏日被单独处理, 不被平均掉")
print("  - 对可靠性约束影响最大")
