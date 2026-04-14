import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
import os
import time

# 解决 Windows 潜在的死锁问题
os.environ["OMP_NUM_THREADS"] = "1"

print("1. 正在读取文件...")
df = pd.read_csv(r"D:\能源互联网综合实验\Cleaned_Data.csv")

print("2. 正在整理时间格式...")
df['接收时间'] = pd.to_datetime(df['接收时间'])
df['Date'] = df['接收时间'].dt.date
df['Time'] = df['接收时间'].dt.time

print("3. 正在生成每日出力矩阵 (Pivot)...")
daily_data = df.pivot(index='Date', columns='Time', values='fact_power').dropna()
X = daily_data.values

# 清理无效数值
X = np.nan_to_num(X)

if X.size == 0:
    print("错误：数据不足以构成完整天，请检查日期。")
else:
    start_time = time.time()
    print(f"4. 正在进行 K-means 聚类（样本：{len(daily_data)}天）...")

    # 减少初始尝试次数 n_init，加快速度
    kmeans = KMeans(n_clusters=3, random_state=42, n_init=1)
    labels = kmeans.fit_predict(X)

    end_time = time.time()
    print(f"计算完成！耗时: {end_time - start_time:.2f} 秒")

    # 5. 先尝试保存数据（不依赖绘图窗口）
    print("5. 正在保存结果数据...")
    typical_days = kmeans.cluster_centers_
    pd.DataFrame(typical_days).to_csv(r"D:\能源互联网综合实验\Typical_Days_Data.csv", index=False)

    # 6. 最后尝试绘图（如果这里卡住，说明是绘图库的问题）
    print("6. 正在尝试绘图，若5秒没出图请手动关闭程序...")
    for i in range(3):
        plt.plot(typical_days[i], label=f"Scene {i + 1}")
    plt.legend()
    plt.title("Check results in D drive if this hangs")
    plt.show()

print("--- 流程结束 ---")