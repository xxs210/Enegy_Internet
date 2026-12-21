"""将M_A拆分为两张独立图片"""
import json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

LOG_DIR = r'D:\能源互联网综合实验\中期改进\04_运行日志'
FIG_DIR = r'D:\能源互联网综合实验\中期改进\figures'

with open(os.path.join(LOG_DIR, 'cleaning_sweep.json'), 'r', encoding='utf-8') as f:
    data = json.load(f)

zs = data['zscore_sweep']
z_vals = [z['z_threshold'] for z in zs]
night = [z['n_night_clamped'] for z in zs]
daytime = [z['n_daytime_interpolated'] for z in zs]
affected = [z['n_affected_days'] for z in zs]

# ============================================================
# 图1：堆叠柱状 + 受影响天数折线（左半部分）
# ============================================================
fig1, ax1 = plt.subplots(figsize=(10, 5.5))

colors_bar = ['#2C3E50', '#E67E22']
ax1.bar(range(len(z_vals)), night, color=colors_bar[0], label='Night Clamped (|Z| > threshold)',
        width=0.55, zorder=3)
ax1.bar(range(len(z_vals)), daytime, bottom=night, color=colors_bar[1],
        label='Daytime Interpolated (|Z| > threshold)', width=0.55, zorder=3)

ax1.set_xticks(range(len(z_vals)))
ax1.set_xticklabels([f'|Z|>{v}' for v in z_vals], fontsize=10)
ax1.set_ylabel('Modified Data Points', fontsize=13, fontweight='bold')
ax1.legend(loc='upper left', fontsize=10, framealpha=0.9)
ax1.set_ylim(0, max(night) + max(daytime) + 120)
ax1.grid(axis='y', alpha=0.3, zorder=0)
ax1.set_title('Z-score Cleaning: Points Modified by Threshold', fontsize=14, fontweight='bold')

# Z=4.0 标注
idx4 = z_vals.index(4.0)
total4 = night[idx4] + daytime[idx4]
ax1.annotate(f'|Z|>4.0\n{total4} points modified\nacross {affected[idx4]} days',
            xy=(idx4, total4), xytext=(idx4 + 0.6, total4 + 100),
            arrowprops=dict(arrowstyle='->', color='#B2182B', lw=1.8),
            fontsize=10, color='#B2182B', fontweight='bold')

# 折线：受影响天数
ax1b = ax1.twinx()
ax1b.plot(range(len(z_vals)), affected, 'o-', color='#B2182B', lw=2.5, markersize=10, zorder=5)
ax1b.set_ylabel('Affected Days', fontsize=13, fontweight='bold', color='#B2182B')
ax1b.tick_params(axis='y', colors='#B2182B')
ax1b.set_ylim(0, max(affected) + 30)

plt.tight_layout()
fig1.savefig(os.path.join(FIG_DIR, 'M_A1_zscore_overview.png'), dpi=300, bbox_inches='tight')
plt.close()
print("M_A1 saved")

# ============================================================
# 图2：日间插值放大（右半部分）
# ============================================================
fig2, ax2 = plt.subplots(figsize=(8, 5))

bars = ax2.bar(range(len(z_vals)), daytime, color='#E67E22', width=0.55, zorder=3, edgecolor='white')
ax2.set_xticks(range(len(z_vals)))
ax2.set_xticklabels([f'|Z|>{v}' for v in z_vals], fontsize=10)
ax2.set_ylabel('Daytime Spikes Interpolated', fontsize=13, fontweight='bold')
ax2.set_title('Z-score Daytime Detail: Spikes Decline Sharply After |Z|>2.5', fontsize=14, fontweight='bold')
ax2.grid(axis='y', alpha=0.3, zorder=0)

for i, (v, d) in enumerate(zip(z_vals, daytime)):
    y_offset = max(daytime) * 0.04
    color = '#B2182B' if d <= 3 else '#2C3E50'
    ax2.text(i, d + y_offset, str(d), ha='center', fontsize=11, fontweight='bold', color=color)

# 标注断崖
ax2.annotate('Cliff: 463 → 20\n(96% drop from\n|Z|>2.0 to |Z|>2.5)',
            xy=(1, daytime[1]), xytext=(3, max(daytime) * 0.6),
            arrowprops=dict(arrowstyle='->', color='#B2182B', lw=1.5),
            fontsize=9, color='#B2182B', fontweight='bold',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.9, edgecolor='#B2182B'))

# 标注Z=4.0
ax2.annotate(f'|Z|>4.0: only {daytime[idx4]} point',
            xy=(idx4, daytime[idx4]), xytext=(idx4 + 0.5, daytime[idx4] + max(daytime) * 0.5),
            arrowprops=dict(arrowstyle='->', color='#27AE60', lw=1.5),
            fontsize=9, color='#27AE60', fontweight='bold')

plt.tight_layout()
fig2.savefig(os.path.join(FIG_DIR, 'M_A2_zscore_daytime.png'), dpi=300, bbox_inches='tight')
plt.close()
print("M_A2 saved")
print("Done.")
