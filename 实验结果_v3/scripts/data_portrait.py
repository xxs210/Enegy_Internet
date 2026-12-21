"""
Data portrait figure — Annual PV output portrait for Daqing, Heilongjiang
Based on Data.csv fact_power, 15-min resolution, 2022-08 ~ 2023-08
"""
import pandas as pd
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
import os, warnings
warnings.filterwarnings('ignore')

# ============================================================
# Nature-figure style
# ============================================================
mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans", "sans-serif"],
    "svg.fonttype": "none",
    "pdf.fonttype": 42,
    "font.size": 7,
    "axes.spines.right": False,
    "axes.spines.top": False,
    "axes.linewidth": 0.8,
    "axes.titlesize": 8,
    "axes.labelsize": 7,
    "xtick.labelsize": 6,
    "ytick.labelsize": 6,
    "legend.fontsize": 6,
    "legend.frameon": False,
    "figure.dpi": 150,
})

DATA_DIR = r"D:\能源互联网综合实验"
OUTPUT_DIR = r"D:\能源互联网综合实验\实验结果_v3\05_图表"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ============================================================
# Data
# ============================================================
df = pd.read_csv(os.path.join(DATA_DIR, "Data.csv"))
df['ts'] = pd.to_datetime(df['接收时间'])
df['date'] = df['ts'].dt.date
df['hour'] = df['ts'].dt.hour
df['month'] = df['ts'].dt.month

# Pivot: days x 96
df['tp'] = df.groupby('date').cumcount()
pv_wide = df.pivot(index='date', columns='tp', values='fact_power')
pv_mat = pv_wide.values  # (n_days, 96)
dates = pd.DatetimeIndex(pv_wide.index)
n_days = len(dates)

# Daily energy (kWh)
daily_e = pv_mat.sum(axis=1) * 0.25

# Hourly mean by month for heatmap
hm = df.pivot_table(index='month', columns='hour', values='fact_power', aggfunc='mean')
mo = [8,9,10,11,12,1,2,3,4,5,6,7]
ml = ['Aug','Sep','Oct','Nov','Dec','Jan','Feb','Mar','Apr','May','Jun','Jul']
hm_data = hm.loc[mo].values

# Monthly energy lists for boxplot
monthly_e = {}
for m in range(1,13):
    mask = dates.month == m
    monthly_e[m] = daily_e[mask]

# Power duration curve (positive only)
pv_pos = df['fact_power'].values
pv_pos = pv_pos[pv_pos > 0]
pv_sorted = np.sort(pv_pos)[::-1]
n_pos = len(pv_sorted)
pct_axis = np.arange(1, n_pos+1) / n_pos * 100

# Key stats
pv_max = df['fact_power'].max()
pv_mean = df['fact_power'].mean()
cf = pv_mean / pv_max * 100
n_extreme = (daily_e < 100).sum()
rolling = pd.Series(daily_e).rolling(window=30, center=True).mean()

# ============================================================
# Colors
# ============================================================
C1 = '#4472C4'     # primary blue
C2 = '#ED7D31'     # accent orange
CG = '#A5A5A5'     # grey
CF = '#D6E4F0'     # light fill

# ============================================================
# Figure
# ============================================================
fig = plt.figure(figsize=(7.2, 6.0), facecolor='white')

# --- Panel A: Heatmap ---
axA = fig.add_axes([0.06, 0.55, 0.42, 0.40])
im = axA.imshow(hm_data, aspect='auto', cmap='YlOrRd', origin='lower',
                extent=[0, 23, -0.5, 11.5])
axA.set_xticks([0,4,8,12,16,20,23])
axA.set_xticklabels(['00:00','04:00','08:00','12:00','16:00','20:00','23:00'])
axA.set_yticks(range(12))
axA.set_yticklabels(ml)
axA.set_xlabel('Hour of day')
axA.set_ylabel('Month')
axA.set_title('A  Average PV power by month and hour (kW)', loc='left', fontweight='bold')
cax = fig.add_axes([0.49, 0.55, 0.012, 0.40])
cb = fig.colorbar(im, cax=cax)
cb.set_label('kW', fontsize=6)

# --- Panel B: Daily energy time series ---
axB = fig.add_axes([0.58, 0.55, 0.38, 0.40])
x = np.arange(n_days)
axB.fill_between(x, daily_e, alpha=0.15, color=C1, edgecolor='none')
axB.plot(x, daily_e, lw=0.3, color=C1, alpha=0.6, label='Daily total')
axB.plot(x, rolling.values, lw=1.0, color=C2, label='30-day rolling mean')
axB.axhline(y=daily_e.mean(), color=CG, lw=0.5, ls='--',
            label=f'Mean: {daily_e.mean():.0f} kWh')

# Mark extreme days
ex_idx = np.where(daily_e < 100)[0]
for idx in ex_idx:
    axB.axvline(x=idx, color='#C00000', lw=0.3, alpha=0.5)

# Month separators
for i in range(1, n_days):
    if dates[i].month != dates[i-1].month:
        axB.axvline(x=i, color=CG, lw=0.2, alpha=0.3)

# Month labels
for m in range(1,13):
    mask = dates.month == m
    if mask.any():
        mid = np.mean(np.where(mask)[0])
        axB.text(mid, daily_e.min()-60, ['J','F','M','A','M','J','J','A','S','O','N','D'][m-1],
                fontsize=5, ha='center', color=CG)

if len(ex_idx) > 0:
    axB.annotate(f'{n_extreme} days\n<100 kWh',
                xy=(ex_idx[0], daily_e[ex_idx[0]]),
                xytext=(ex_idx[0]+30, daily_e[ex_idx[0]]+250),
                fontsize=5, color='#C00000',
                arrowprops=dict(arrowstyle='->', color='#C00000', lw=0.5))

axB.set_xlim(0, n_days-1)
axB.set_ylabel('Daily energy (kWh)')
axB.set_title('B  Daily PV energy & 30-day rolling mean', loc='left', fontweight='bold')
axB.legend(fontsize=5.5, loc='upper right')

# --- Panel C: Monthly boxplot ---
axC = fig.add_axes([0.06, 0.08, 0.42, 0.38])
bp_data = [monthly_e[m] / 1000.0 for m in mo]
bp = axC.boxplot(bp_data, positions=range(12), widths=0.55,
                 patch_artist=True, showfliers=False,
                 medianprops={'color': C2, 'lw': 0.8},
                 whiskerprops={'lw': 0.5},
                 capprops={'lw': 0.5},
                 boxprops={'lw': 0.5})
for patch in bp['boxes']:
    patch.set_facecolor(CF)
    patch.set_alpha(0.7)
for i, vals in enumerate(bp_data):
    jit = np.random.normal(0, 0.06, len(vals))
    axC.scatter(np.full(len(vals), i) + jit, vals, s=3, alpha=0.15, color=C1, edgecolor='none')

axC.set_xticks(range(12))
axC.set_xticklabels(ml)
axC.set_ylabel('Daily energy (MWh)')
axC.set_title('C  Monthly daily-energy distribution', loc='left', fontweight='bold')
axC.axhline(y=daily_e.mean()/1000, color=CG, lw=0.5, ls='--')

# --- Panel D: Power duration curve ---
axD = fig.add_axes([0.58, 0.08, 0.38, 0.38])
axD.fill_between(pct_axis, pv_sorted, alpha=0.2, color=C1)
axD.plot(pct_axis, pv_sorted, lw=0.8, color=C1)
axD.axhline(y=pv_max, color=C2, lw=0.4, ls=':', alpha=0.6)

for pct in [10, 50, 90]:
    val = np.percentile(pv_sorted, 100-pct)
    axD.axhline(y=val, color=CG, lw=0.3, ls='--')
    axD.text(98, val, f'P{pct} {val:.0f}kW', fontsize=4.5, ha='left', va='center', color='#666')

axD.set_xlabel('Percentage of time (%)')
axD.set_ylabel('PV power (kW)')
axD.set_title('D  Power duration curve (positive output)', loc='left', fontweight='bold')
axD.set_xlim(0, 100)

info = f'Max: {pv_max:.0f} kW\nMean: {pv_mean:.0f} kW\nCF: {cf:.1f}%'
axD.text(0.97, 0.93, info, transform=axD.transAxes, fontsize=5.5,
         va='top', ha='right', bbox=dict(boxstyle='round,pad=0.3',
         facecolor='white', edgecolor=CG, alpha=0.8, lw=0.5))

# ============================================================
# Titles & footnotes
# ============================================================
fig.suptitle('Data Portrait: Daqing PV Output (2022-08 ~ 2023-08)',
             x=0.02, y=0.985, ha='left', fontsize=9, fontweight='bold')
fig.text(0.02, 0.01,
         f'Source: Data.csv, {n_days} days, 15-min resolution. '
         f'PV peak: {pv_max:.0f} kW, capacity factor: {cf:.1f}%. '
         f'Extreme low-output days (<100 kWh): {n_extreme}. '
         f'Winter/summer monthly ratio: {monthly_e[12].mean()/monthly_e[8].mean()*100:.0f}%.',
         fontsize=5, color='#888888')

# ============================================================
# Export
# ============================================================
for fmt, dpi in [('svg', None), ('pdf', None), ('png', 300)]:
    path = os.path.join(OUTPUT_DIR, f'data_portrait.{fmt}')
    fig.savefig(path, dpi=dpi, bbox_inches='tight', facecolor='white')
    print(f'Saved: {path}')

plt.close()
print('Done.')
