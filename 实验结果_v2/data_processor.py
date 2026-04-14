import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
import os
import time

# 解决 Windows 潜在的死锁问题
os.environ["OMP_NUM_THREADS"] = "1"

def preprocess_and_cluster_data(input_csv_path, output_pv_path, output_load_path, n_clusters=3, pv_column='fact_power', load_scale_factor=0.7):
    print(f"1. 正在读取文件: {input_csv_path}...")
    try:
        df = pd.read_csv(input_csv_path)
    except FileNotFoundError:
        print(f"错误：文件 {input_csv_path} 未找到。请确保文件存在。")
        return

    print("2. 正在整理时间格式...")
    df['接收时间'] = pd.to_datetime(df['接收时间'])
    df['Date'] = df['接收时间'].dt.date
    df['Time'] = df['接收时间'].dt.time

    # --- 3. 处理光伏数据 ---
    print(f"3.1 正在生成每日光伏出力矩阵 ({pv_column})...")
    pv_daily_data = df.pivot(index='Date', columns='Time', values=pv_column).dropna()
    X_pv = pv_daily_data.values
    X_pv = np.nan_to_num(X_pv) # 清理无效数值

    if X_pv.size == 0:
        print("错误：光伏数据不足以构成完整天。")
        return

    # --- 4. 假定生成负载数据 ---
    print("4. 正在假定生成每日负载数据...")
    # 简单的负载曲线形状：早上和晚上有峰值，中午和夜间较低
    # 假设负载的最大值与光伏的最大值相关联
    max_pv_power = pv_daily_data.max().max() if not pv_daily_data.empty else 100
    base_load_profile = np.array([
        0.1, 0.08, 0.07, 0.06, 0.06, 0.08, 0.15, 0.3, 0.5, 0.6, 0.55, 0.5, # 00:00 - 11:45
        0.45, 0.4, 0.45, 0.5, 0.6, 0.7, 0.8, 0.9, 0.85, 0.7, 0.5, 0.3      # 12:00 - 23:45
    ]) * max_pv_power * load_scale_factor # 乘以最大光伏功率和缩放因子

    # 将24小时数据扩展到96个15分钟间隔
    load_profile_96 = np.interp(np.linspace(0, 23.75, 96), np.linspace(0, 23.75, 24), base_load_profile)
    
    # 为每一天生成负载数据
    load_daily_data = pd.DataFrame(index=pv_daily_data.index, columns=pv_daily_data.columns)
    for date_idx in load_daily_data.index:
        # 可以添加一些随机性，使每天的负载略有不同
        daily_variation = np.random.normal(1, 0.05, size=96) # 5%的随机波动
        load_daily_data.loc[date_idx] = load_profile_96 * daily_variation

    X_load = load_daily_data.values
    X_load = np.nan_to_num(X_load) # 清理无效数值

    if X_load.size == 0:
        print("错误：负载数据不足以构成完整天。")
        return

    # --- 5. K-means 聚类光伏数据 ---
    print(f"5.1 正在进行 K-means 聚类光伏数据（样本：{len(pv_daily_data)}天）...")
    start_time_pv = time.time()
    kmeans_pv = KMeans(n_clusters=n_clusters, random_state=42, n_init='auto') # 使用'auto'确保更好的聚类
    labels_pv = kmeans_pv.fit_predict(X_pv)
    end_time_pv = time.time()
    print(f"光伏聚类完成！耗时: {end_time_pv - start_time_pv:.2f} 秒")
    
    typical_pv_days = kmeans_pv.cluster_centers_
    pd.DataFrame(typical_pv_days).to_csv(output_pv_path, index=False)
    print(f"典型光伏日数据已保存到: {output_pv_path}")

    # --- 6. K-means 聚类负载数据 ---
    print(f"6.1 正在进行 K-means 聚类负载数据（样本：{len(load_daily_data)}天）...")
    start_time_load = time.time()
    kmeans_load = KMeans(n_clusters=n_clusters, random_state=42, n_init='auto') # 使用'auto'确保更好的聚类
    labels_load = kmeans_load.fit_predict(X_load)
    end_time_load = time.time()
    print(f"负载聚类完成！耗时: {end_time_load - start_time_load:.2f} 秒")
    
    typical_load_days = kmeans_load.cluster_centers_
    pd.DataFrame(typical_load_days).to_csv(output_load_path, index=False)
    print(f"典型负载日数据已保存到: {output_load_path}")

    # --- 7. 绘图可视化 ---
    print("7. 正在生成典型日曲线图...")
    plt.figure(figsize=(12, 6))
    for i in range(n_clusters):
        plt.plot(typical_pv_days[i], label=f"Typical PV Scene {i + 1}")
    plt.title("Typical PV Day Profiles")
    plt.xlabel("Time Point (15-min intervals)")
    plt.ylabel("Power (kW)")
    plt.legend()
    plt.grid(True)
    plt.savefig("typical_pv_days.png") # 保存图片
    # plt.show() # 不在自动化流程中显示

    plt.figure(figsize=(12, 6))
    for i in range(n_clusters):
        plt.plot(typical_load_days[i], label=f"Typical Load Scene {i + 1}")
    plt.title("Typical Load Day Profiles (Assumed)")
    plt.xlabel("Time Point (15-min intervals)")
    plt.ylabel("Power (kW)")
    plt.legend()
    plt.grid(True)
    plt.savefig("typical_load_days.png") # 保存图片
    # plt.show() # 不在自动化流程中显示
    print("典型日曲线图已保存为 typical_pv_days.png 和 typical_load_days.png。")

    print("--- 流程结束 ---")

if __name__ == "__main__":
    # 定义输入输出文件路径
    input_file = "Data.csv"
    output_pv_file = "typical_pv_data.csv"
    output_load_file = "typical_load_data.csv"
    
    # 运行数据处理器
    preprocess_and_cluster_data(input_file, output_pv_file, output_load_file)
