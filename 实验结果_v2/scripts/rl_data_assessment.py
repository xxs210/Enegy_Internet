import pandas as pd
import numpy as np
import os

root = r"D:\能源互联网综合实验"
df = pd.read_csv(os.path.join(root, "Data.csv"))
df['date'] = pd.to_datetime(df['接收时间']).dt.date
n_days = df['date'].nunique()

print("=== 现有数据规模 ===")
print(f"实际天数: {n_days}")
print(f"每天时间点数: {len(df) // n_days}")
print(f"总数据点: {len(df)}")

fp = df["fact_power"]
print(f"\n光伏出力(fact_power)统计:")
print(f"  非零点数: {(fp > 0).sum()}")
print(f"  零值点数: {(fp == 0).sum()}")
print(f"  NaN点数: {fp.isna().sum()}")
print(f"  最大值: {fp.max():.1f} kW")
print(f"  均值: {fp.mean():.1f} kW")
print(f"  标准差: {fp.std():.1f} kW")

# 日级别统计
daily = df.groupby('date')['fact_power'].agg(['sum', 'max', 'mean'])
print(f"\n日级别统计:")
print(f"  日总出力范围: {daily['sum'].min():.0f} ~ {daily['sum'].max():.0f} kWh")
print(f"  日最大出力范围: {daily['max'].min():.1f} ~ {daily['max'].max():.1f} kW")
print(f"  低出力天(<100kWh): {(daily['sum'] < 100).sum()}天")
print(f"  零出力天: {(daily['sum'] == 0).sum()}天")

# 季节分布
df['month'] = pd.to_datetime(df['接收时间']).dt.month
season_map = {12: '冬', 1: '冬', 2: '冬', 3: '春', 4: '春', 5: '春',
              6: '夏', 7: '夏', 8: '夏', 9: '秋', 10: '秋', 11: '秋'}
df['season'] = df['month'].map(season_map)
season_days = df.groupby('season')['date'].nunique()
print(f"\n季节分布:")
for s, d in season_days.items():
    print(f"  {s}: {d}天")

print("\n" + "=" * 60)
print("  强化学习数据需求评估")
print("=" * 60)

print(f"\n--- 问题建模 ---")
print(f"状态空间: 5种SOC + PV预测 + Load预测 = 7维连续空间")
print(f"动作空间: 5种储能充放电功率 = 5维连续空间")
print(f"单episode: 96步/天")
print(f"决策频率: 每15分钟一次")

print(f"\n--- 训练数据需求 ---")
print(f"典型RL训练步数: 1e5 ~ 1e7 步")
print(f"  1e5步 = {1e5/96:.0f}天 ≈ {1e5/96/365:.1f}年")
print(f"  1e6步 = {1e6/96:.0f}天 ≈ {1e6/96/365:.1f}年")
print(f"  1e7步 = {1e7/96:.0f}天 ≈ {1e7/96/365:.1f}年")

print(f"\n--- 现有数据评估 ---")
print(f"现有完整天数: {n_days}天 ≈ {n_days/365:.1f}年")
print(f"现有数据点: {len(df)}个 (96点/天)")
print(f"可支撑的最大训练步数(无重复): {n_days * 96}步")

print(f"\n--- 数据充分性判断 ---")
if n_days >= 365:
    print(f"✅ 调度层RL(单日episode): 数据充足")
    print(f"   395天 >> 1e5步/96 ≈ 1041天需求(需数据增强)")
    print(f"   通过随机扰动可轻松扩展到1e5+步")
else:
    print(f"❌ 调度层RL: 数据不足")

print(f"\n⚠️  容量配置层RL: 数据严重不足")
print(f"   容量决策是静态的(一次性决策), 不是序列决策")
print(f"   RL不适用于容量优化, 应保持GA/DE等优化算法")
print(f"   RL仅适用于内层调度优化")

print(f"\n--- 数据增强方案 ---")
print(f"方案1: 随机噪声扰动")
print(f"  对每天数据添加N(0, σ)噪声, σ=5%~10%")
print(f"  395天 × 100次扰动 = 39,500天训练数据")
print(f"  风险: 可能生成物理不合理的场景")
print(f"")
print(f"方案2: 季节性插值")
print(f"  同季节天内线性插值生成新场景")
print(f"  395天 × 4季节 × 10插值 = ~15,800天")
print(f"  优势: 保持季节特征")
print(f"")
print(f"方案3: GAN/VAE生成")
print(f"  训练生成模型学习PV/Load分布")
print(f"  可生成无限量新场景")
print(f"  风险: 395天训练GAN可能过拟合")
print(f"")
print(f"方案4: 参数化环境(推荐)")
print(f"  用统计模型(PV出力=辐射×效率×温度系数)")
print(f"  结合气象参数生成任意场景")
print(f"  优势: 物理可解释, 数据无限")
print(f"  现有气象数据: 总辐射/直接辐射/温度/湿度等16列")

# 检查气象数据丰富度
weather_cols = [c for c in df.columns if c not in ['接收时间', 'fact_power', 'date', 'season', 'month']]
print(f"\n--- 气象数据丰富度 ---")
print(f"可用气象特征: {len(weather_cols)}个")
for c in weather_cols:
    non_null = df[c].notna().sum()
    print(f"  {c}: {non_null}/{len(df)} 非空 ({non_null/len(df)*100:.1f}%)")
