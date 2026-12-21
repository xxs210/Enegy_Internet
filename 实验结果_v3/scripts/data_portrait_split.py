"""
数据画像 — 拆分为 4 张独立图
A: 全年热力图  B: 日总能量时序  C: 月度箱线  D: 出力持续曲线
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

df = pd.read_csv(os.path.join(DATA_DIR, "Data.csv"))
df['ts'] = pd.to_datetime(df['接收时间'])
df['date'] = df['ts'].dt.date
df['hour'] = df['ts'].dt.hour
df['month'] = df['ts'].dt.month
df['tp'] = df.groupby('date').cumcount()

pv_wide = df.pivot(index='date', columns='tp', values='fact_power')
pv_mat = pv_wide.values
dates = pd.DatetimeIndex(pv_wide.index)
n_days = len(dates)
daily_e = pv_mat.sum(axis=1) * 0.25

C1, C2, CG, CF = '#4472C4', '#ED7D31', '#A5A5A5', '#D6E4F0'

def save_fig(fig, name):
    for fmt, dpi in [('svg', None), ('pdf', None), ('png', 300)]:
        path = os.path.join(OUTPUT_DIR, f'{name}.{fmt}')
        fig.savefig(path, dpi=dpi, bbox_inches='tight', facecolor='white')
    print(f'  {name} saved (svg/pdf/png)')

# ====== A: Annual heatmap ======
hm = df.pivot_table(index='month', columns='hour', values='fact_power', aggfunc='mean')
mo = [8,9,10,11,12,1,2,3,4,5,6,7]
ml = ['Aug','Sep','Oct','Nov','Dec','Jan','Feb','Mar','Apr','May','Jun','Jul']
hm_data = hm.loc[mo].values

figA, ax = plt.subplots(figsize=(5.5, 3.8), facecolor='white')
im = ax.imshow(hm_data, aspect='auto', cmap='YlOrRd', origin='lower', extent=[0,23,-0.5,11.5])
ax.set_xticks([0,4,8,12,16,20,23])
ax.set_xticklabels(['00:00','04:00','08:00','12:00','16:00','20:00','23:00'])
ax.set_yticks(range(12)); ax.set_yticklabels(ml)
ax.set_xlabel('Hour of day'); ax.set_ylabel('Month')
ax.set_title('Average PV Power by Month and Hour (kW)', fontweight='bold')
cb = figA.colorbar(im, ax=ax, shrink=0.92, pad=0.02); cb.set_label('kW')
save_fig(figA, 'A_heatmap'); plt.close(figA)

# ====== B: Daily energy time series ======
rolling = pd.Series(daily_e).rolling(window=30, center=True).mean()
x = np.arange(n_days)
ex_idx = np.where(daily_e < 100)[0]

figB, ax = plt.subplots(figsize=(7.0, 3.0), facecolor='white')
ax.fill_between(x, daily_e, alpha=0.12, color=C1, edgecolor='none')
ax.plot(x, daily_e, lw=0.3, color=C1, alpha=0.6, label='Daily total energy')
ax.plot(x, rolling.values, lw=1.2, color=C2, label='30-day rolling mean')
ax.axhline(y=daily_e.mean(), color=CG, lw=0.6, ls='--',
           label=f'Annual mean: {daily_e.mean():.0f} kWh')
for idx in ex_idx:
    ax.axvline(x=idx, color='#C00000', lw=0.3, alpha=0.4)
for i in range(1, n_days):
    if dates[i].month != dates[i-1].month:
        ax.axvline(x=i, color=CG, lw=0.2, alpha=0.25)
for m in range(1,13):
    mask = dates.month == m
    if mask.any():
        ax.text(np.mean(np.where(mask)[0]), daily_e.min()-70,
                ['J','F','M','A','M','J','J','A','S','O','N','D'][m-1],
                fontsize=6, ha='center', color=CG)
ax.set_xlim(0, n_days-1)
ax.set_ylabel('Daily energy (kWh)')
ax.set_title('Daily PV Energy & 30-Day Rolling Mean', fontweight='bold')
ax.legend(fontsize=6.5, loc='upper right')
save_fig(figB, 'B_daily_energy'); plt.close(figB)

# ====== C: Monthly boxplot ======
monthly_e = {m: daily_e[dates.month==m] for m in range(1,13)}
bp_data = [monthly_e[m]/1000 for m in mo]

figC, ax = plt.subplots(figsize=(5.5, 3.5), facecolor='white')
bp = ax.boxplot(bp_data, positions=range(12), widths=0.55, patch_artist=True, showfliers=False,
                medianprops={'color': C2, 'lw': 0.8}, whiskerprops={'lw': 0.5},
                capprops={'lw': 0.5}, boxprops={'lw': 0.5})
for p in bp['boxes']:
    p.set_facecolor(CF); p.set_alpha(0.7)
for i, vals in enumerate(bp_data):
    jit = np.random.normal(0, 0.06, len(vals))
    ax.scatter(np.full(len(vals), i)+jit, vals, s=4, alpha=0.12, color=C1, edgecolor='none')
ax.set_xticks(range(12)); ax.set_xticklabels(ml)
ax.set_ylabel('Daily energy (MWh)')
ax.set_title('Monthly Daily-Energy Distribution', fontweight='bold')
ax.axhline(y=daily_e.mean()/1000, color=CG, lw=0.6, ls='--',
           label=f'Annual mean: {daily_e.mean()/1000:.1f} MWh')
ax.legend(fontsize=6.5)
save_fig(figC, 'C_monthly_boxplot'); plt.close(figC)

# ====== D: Power duration curve ======
pv_pos = df['fact_power'].values; pv_pos = pv_pos[pv_pos>0]
pv_sorted = np.sort(pv_pos)[::-1]; n_pos = len(pv_sorted)
pct_axis = np.arange(1,n_pos+1)/n_pos*100
pv_max = df['fact_power'].max(); pv_mean = df['fact_power'].mean(); cf = pv_mean/pv_max*100

figD, ax = plt.subplots(figsize=(5.0, 3.5), facecolor='white')
ax.fill_between(pct_axis, pv_sorted, alpha=0.15, color=C1)
ax.plot(pct_axis, pv_sorted, lw=1.0, color=C1)
ax.axhline(y=pv_max, color=C2, lw=0.5, ls=':', alpha=0.5)
for pct in [10,50,90]:
    val = np.percentile(pv_sorted, 100-pct)
    ax.axhline(y=val, color=CG, lw=0.4, ls='--')
    ax.text(98, val, f'P{pct}={val:.0f}kW', fontsize=6, ha='left', va='center', color='#555')
ax.set_xlabel('Percentage of time (%)'); ax.set_ylabel('PV power (kW)')
ax.set_title('Power Duration Curve (positive output only)', fontweight='bold')
ax.set_xlim(0,100)
info = f'Max: {pv_max:.0f} kW\nMean: {pv_mean:.0f} kW\nCF: {cf:.1f}%'
ax.text(0.97, 0.93, info, transform=ax.transAxes, fontsize=6.5, va='top', ha='right',
        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=CG, alpha=0.85, lw=0.5))
save_fig(figD, 'D_duration_curve'); plt.close(figD)

print('Done — 4 individual figures generated.')
