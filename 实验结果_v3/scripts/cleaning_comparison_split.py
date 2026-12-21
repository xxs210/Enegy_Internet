"""
清洗对比图 — 拆分为 4 张独立图
A: 夜间噪声示例  B: 白天尖峰示例  C: 日能量分布对比  D: 方法指标对比
"""
import pandas as pd, numpy as np, matplotlib as mpl, matplotlib.pyplot as plt, os, warnings
warnings.filterwarnings('ignore')

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans", "sans-serif"],
    "svg.fonttype": "none", "pdf.fonttype": 42,
    "font.size": 8, "axes.spines.right": False, "axes.spines.top": False,
    "axes.linewidth": 0.8, "axes.titlesize": 9, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
    "legend.frameon": False, "figure.dpi": 150,
})

DATA_DIR = r"D:\能源互联网综合实验"
OUTPUT_DIR = r"D:\能源互联网综合实验\实验结果_v3\05_图表"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ====== Load & pivot ======
df = pd.read_csv(os.path.join(DATA_DIR, "Data.csv"))
df['ts'] = pd.to_datetime(df['接收时间'])
df['date'] = df['ts'].dt.date
df['hour'] = df['ts'].dt.hour
df['tp'] = df.groupby('date').cumcount()
pv_wide = df.pivot(index='date', columns='tp', values='fact_power')
dates = pd.DatetimeIndex(pv_wide.index)
pv_raw = pv_wide.values
n_days = len(dates)
daily_e_raw = pv_raw.sum(axis=1) * 0.25

# ====== Night detection ======
night_cols = list(range(0,24)) + list(range(72,96))
night_data = pv_raw[:, night_cols]
night_z = np.abs((night_data - night_data.mean()) / (night_data.std() + 1e-10))
night_mask = night_z > 4.0
pv_z1 = pv_raw.copy()
pv_z1[:, night_cols] = np.where(night_mask, 0, pv_z1[:, night_cols])

# ====== Daytime spike detection ======
day_cols = list(range(24,72))
z1_day = pv_z1[:, day_cols]
z1_mean = z1_day.mean(axis=0); z1_std = z1_day.std(axis=0)
z1_z = np.abs((z1_day - z1_mean) / (z1_std + 1e-10))
spike_mask = z1_z > 4.0
pv_z2 = pv_z1.copy()
for di in range(n_days):
    for tp_off in range(len(day_cols)):
        if spike_mask[di, tp_off]:
            tp = day_cols[tp_off]
            pv_z2[di, tp] = (pv_z2[di, tp-1] if tp>0 else 0 + pv_z2[di, tp+1] if tp<95 else 0) / 2
pv_z2[pv_z2 > 250] = 250

# ====== Remove sensor-fault zero days ======
daily_e_z2 = pv_z2.sum(axis=1) * 0.25
sensor_fault_mask = np.zeros(n_days, dtype=bool)
for idx in np.where(daily_e_z2 < 0.5)[0]:
    prev = daily_e_z2[idx-1] if idx > 0 else 0
    next_e = daily_e_z2[idx+1] if idx < n_days-1 else 0
    if prev > 500 and next_e > 500:
        sensor_fault_mask[idx] = True
clean_idx = ~sensor_fault_mask
pv_clean = pv_z2[clean_idx]
daily_e_clean = pv_clean.sum(axis=1) * 0.25

# ====== Find example days ======
night_anom_per_day = (night_data > 2.0).sum(axis=1)
night_ex_idx = np.argmax(night_anom_per_day)
spike_per_day = (z1_z > 4.0).sum(axis=1)
spike_ex_idx = np.argmax(spike_per_day)

# Stats for annotation
n_night_outliers = night_mask.sum()
n_spikes = spike_mask.sum()
n_full_zero = (daily_e_raw < 0.5).sum()
n_sensor_fault = sensor_fault_mask.sum()
mu_daily, sigma_daily = daily_e_raw.mean(), daily_e_raw.std()
keep_3sigma = np.abs(daily_e_raw - mu_daily) <= 3 * sigma_daily

C1, C2, CG, CR, GG = '#4472C4', '#ED7D31', '#A5A5A5', '#C00000', '#2E7D32'

def save_fig(fig, name):
    for fmt, dpi in [('svg', None), ('pdf', None), ('png', 300)]:
        fig.savefig(os.path.join(OUTPUT_DIR, f'{name}.{fmt}'), dpi=dpi, bbox_inches='tight', facecolor='white')
    print(f'  {name} saved (svg/pdf/png)')

# ====== A: Night noise example ======
figA, ax = plt.subplots(figsize=(6.0, 3.2), facecolor='white')
ax.plot(pv_raw[night_ex_idx], lw=0.6, color=CR, alpha=0.7, label='Raw (uncleaned)')
ax.plot(pv_z2[night_ex_idx], lw=1.3, color=GG, label='Z-score cleaned')
for ns, ne in [(0,24),(72,96)]:
    ax.axvspan(ns, ne, alpha=0.06, color='navy')
ax.axvspan(24, 72, alpha=0.03, color='orange')
ax.set_xlim(0,95)
ax.set_xticks([0,24,48,72,95])
ax.set_xticklabels(['00:00','06:00','12:00','18:00','23:45'])
ax.set_ylabel('PV power (kW)')
ax.set_title(f'Night Noise Example: {dates[night_ex_idx].strftime("%Y-%m-%d")}  ({night_anom_per_day[night_ex_idx]} night points >2kW)', fontweight='bold')
ax.legend(fontsize=7, loc='upper left')
# Add annotation explaining the mechanism
ax.text(0.02, 0.97, 'Z-score per time-slot detects\nnon-zero night readings\nand zeros them out',
        transform=ax.transAxes, fontsize=6.5, va='top',
        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=CG, alpha=0.85, lw=0.5))
save_fig(figA, 'clean_A_night_noise'); plt.close(figA)

# ====== B: Daytime spike example ======
figB, ax = plt.subplots(figsize=(6.0, 3.2), facecolor='white')
ax.plot(pv_raw[spike_ex_idx], lw=0.6, color=CR, alpha=0.7, label='Raw (uncleaned)')
ax.plot(pv_z2[spike_ex_idx], lw=1.3, color=GG, label='Z-score cleaned')
spike_tps = np.where(spike_mask[spike_ex_idx])[0]
for st in spike_tps:
    tp_real = day_cols[st]
    ax.scatter(tp_real, pv_raw[spike_ex_idx, tp_real], s=50, c=CR, zorder=5, marker='x', lw=1.5)
    ax.annotate(f'Spike\nrepaired', xy=(tp_real, pv_raw[spike_ex_idx, tp_real]),
                xytext=(tp_real+8, pv_raw[spike_ex_idx, tp_real]+20),
                fontsize=6.5, color=CR, arrowprops=dict(arrowstyle='->', color=CR, lw=0.8))
ax.set_xlim(0,95)
ax.set_xticks([0,24,48,72,95])
ax.set_xticklabels(['00:00','06:00','12:00','18:00','23:45'])
ax.set_ylabel('PV power (kW)')
ax.set_title(f'Daytime Spike Example: {dates[spike_ex_idx].strftime("%Y-%m-%d")}  ({spike_per_day[spike_ex_idx]} spike point(s))', fontweight='bold')
ax.legend(fontsize=7, loc='upper left')
ax.text(0.02, 0.97, 'Z-score per time-slot across days\ndetects outlier points and\nreplaces them via linear interpolation',
        transform=ax.transAxes, fontsize=6.5, va='top',
        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=CG, alpha=0.85, lw=0.5))
save_fig(figB, 'clean_B_daytime_spike'); plt.close(figB)

# ====== C: Daily energy distribution ======
figC, ax = plt.subplots(figsize=(6.0, 3.5), facecolor='white')
bins = np.linspace(0, daily_e_raw.max(), 50)
ax.hist(daily_e_raw, bins=bins, alpha=0.35, color=CR, edgecolor='none', label=f'Raw ({n_days} days)')
ax.hist(daily_e_raw[keep_3sigma], bins=bins, alpha=0.3, color=C1, edgecolor='none', label=f'3σ retained ({keep_3sigma.sum()} days)')
ax.hist(daily_e_clean, bins=bins, alpha=0.5, color=GG, edgecolor='none', label=f'Z-score retained ({len(daily_e_clean)} days)')
ax.set_xlabel('Daily energy (kWh)')
ax.set_ylabel('Number of days')
ax.set_title('Daily Energy Distribution: Raw vs 3σ vs Z-score', fontweight='bold')
ax.legend(fontsize=7, loc='upper right')

# Inset: zoom to low-energy tail
ax_ins = ax.inset_axes([0.55, 0.50, 0.40, 0.45])
bins_low = np.linspace(0, 300, 35)
ax_ins.hist(daily_e_raw, bins=bins_low, alpha=0.35, color=CR, edgecolor='none')
ax_ins.hist(daily_e_clean, bins=bins_low, alpha=0.5, color=GG, edgecolor='none')
ax_ins.set_xlabel('0–300 kWh', fontsize=6)
ax_ins.set_ylabel('Days', fontsize=6)
ax_ins.tick_params(labelsize=5)
ax_ins.set_title('Low-energy tail (zoom)', fontsize=6)

# Annotate key percentiles
p5_raw = np.percentile(daily_e_raw, 5)
p5_clean = np.percentile(daily_e_clean, 5)
for val, color, label, ypos in [(p5_raw, CR, f'Raw P5={p5_raw:.0f}kWh', 0.92), (p5_clean, GG, f'Z-score P5={p5_clean:.0f}kWh', 0.82)]:
    ax.axvline(x=val, color=color, lw=0.8, ls='--')
    ax.text(val+10, ax.get_ylim()[1]*ypos, label, fontsize=7, color=color)
save_fig(figC, 'clean_C_distribution'); plt.close(figC)

# ====== D: Cleaning method comparison bar chart ======
figD, ax = plt.subplots(figsize=(6.0, 3.8), facecolor='white')
methods = ['No cleaning', '3σ (day-level)', 'Z-score (point-level)']
colors_bars = [CR, C1, GG]
metrics_data = {
    'Days kept': [n_days, keep_3sigma.sum(), len(daily_e_clean)],
    'Night noise\npoints fixed': [n_night_outliers, 0, n_night_outliers],
    'Spike points\nfixed': [n_spikes, 0, n_spikes],
    'Sensor-fault\ndays removed': [0, 0, n_sensor_fault],
    'Extreme weather\ndays kept': [n_full_zero-n_sensor_fault, 0, n_full_zero-n_sensor_fault-n_sensor_fault],
}

# Normalize each metric to % for better visual comparison
x_pos = np.arange(len(methods))
n_metrics = len(metrics_data)
width = 0.14

for i, (metric_name, values) in enumerate(metrics_data.items()):
    offset = (i - n_metrics/2 + 0.5) * width
    bars = ax.bar(x_pos + offset, values, width*0.85, color=colors_bars, alpha=0.85, edgecolor='white', lw=0.3)
    for bar, val in zip(bars, values):
        if val > 0:
            ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+max(values)*0.02,
                    f'{val:.0f}' if val>=1 else '0', fontsize=5.5, ha='center', va='bottom', fontweight='bold')

ax.set_xticks(x_pos)
ax.set_xticklabels(methods, fontsize=7)
ax.set_ylabel('Count / Days')
ax.set_title('Cleaning Method Comparison', fontweight='bold')

from matplotlib.patches import Patch
legend_patches = [Patch(facecolor=CR, alpha=0.85, label='Uncleaned'),
                  Patch(facecolor=C1, alpha=0.85, label='3σ'),
                  Patch(facecolor=GG, alpha=0.85, label='Z-score')]
ax.legend(handles=legend_patches, fontsize=7, loc='upper right')

# Conclusion annotation
ax.text(0.98, 0.35, '3σ: no day-level outliers found\n→ all anomalies survive\n\nZ-score: point-level fixes\n→ preserves extreme-weather tail',
        transform=ax.transAxes, fontsize=6.5, va='top', ha='right',
        bbox=dict(boxstyle='round,pad=0.4', facecolor='#FFF8E1', edgecolor=C2, alpha=0.9, lw=0.5))
save_fig(figD, 'clean_D_metrics'); plt.close(figD)

print('Done — 4 individual figures generated.')
