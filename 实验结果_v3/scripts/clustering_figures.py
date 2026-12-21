"""
聚类对比图 — 4张独立图
A: 权重分布对比  B: 典型日PV曲线  C: DBSCAN PCA散点  D: 质量指标汇总
"""
import pandas as pd, numpy as np, json, os, matplotlib as mpl, matplotlib.pyplot as plt, warnings
warnings.filterwarnings('ignore')

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans", "sans-serif"],
    "svg.fonttype": "none", "pdf.fonttype": 42,
    "font.size": 8, "axes.spines.right": False, "axes.spines.top": False,
    "axes.linewidth": 0.8, "axes.titlesize": 9, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 6.5,
    "legend.frameon": False, "figure.dpi": 150,
})

DATA_DIR = r"D:\能源互联网综合实验\实验结果_v3\06_数据"
OUTPUT_DIR = r"D:\能源互联网综合实验\实验结果_v3\05_图表"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Load full clustering results
with open(os.path.join(DATA_DIR, "clustering_results_full.json"), "r") as f:
    res = json.load(f)

# Load typical day CSVs
def load_typical(name):
    pv = pd.read_csv(os.path.join(DATA_DIR, f"typical_pv_{name}.csv")).values
    load = pd.read_csv(os.path.join(DATA_DIR, f"typical_load_{name}.csv")).values
    return pv, load

pv_km, ld_km = load_typical("kmeans")
pv_hc, ld_hc = load_typical("hierarchical")
pv_db, ld_db = load_typical("dbscan")

C1, C2, C3 = '#4472C4', '#ED7D31', '#2E7D32'
CG, CR = '#A5A5A5', '#C00000'
PALETTE_KM = ['#4472C4', '#5B9BD5', '#9DC3E6']
PALETTE_HC = ['#4472C4', '#5B9BD5', '#9DC3E6']
PALETTE_DB = ['#9DC3E6', '#5B9BD5', '#4472C4', '#2F5597']

def save_fig(fig, name):
    for fmt, dpi in [('svg', None), ('pdf', None), ('png', 300)]:
        fig.savefig(os.path.join(OUTPUT_DIR, f'{name}.{fmt}'), dpi=dpi, bbox_inches='tight', facecolor='white')
    print(f'  {name} saved')

# ============================================================
# A: Weight distribution comparison
# ============================================================
km_w = [res["kmeans"]["clusters"][str(i)]["weight"] for i in range(3)]
hc_w = [res["hierarchical"]["clusters"][str(i)]["weight"] for i in range(3)]
db_w = [res["dbscan"]["clusters"][str(i)]["weight"] for i in range(res["dbscan"]["clusters"].__len__())]

km_e = [res["kmeans"]["clusters"][str(i)]["mean_daily_energy_kwh"] for i in range(3)]
hc_e = [res["hierarchical"]["clusters"][str(i)]["mean_daily_energy_kwh"] for i in range(3)]
db_e = [res["dbscan"]["clusters"][str(i)]["mean_daily_energy_kwh"] for i in range(res["dbscan"]["clusters"].__len__())]

figA, axes = plt.subplots(1, 3, figsize=(7.5, 2.8), facecolor='white')

# K-means
colors_km = [PALETTE_KM[0], PALETTE_KM[1], PALETTE_KM[2]]
bars = axes[0].bar(range(3), km_w, color=colors_km, alpha=0.85, edgecolor='white', lw=0.3)
for i, (w, e) in enumerate(zip(km_w, km_e)):
    axes[0].text(i, w+0.01, f'{w*100:.1f}%\n{e:.0f}kWh', fontsize=5.5, ha='center', va='bottom')
axes[0].set_xticks(range(3)); axes[0].set_xticklabels(['Low PV','Mid','High'])
axes[0].set_ylim(0, 0.65)
axes[0].set_ylabel('Weight')
axes[0].set_title('K-means (k=3)\nBalanced weights', fontsize=8, fontweight='bold')

# Hierarchical
bars = axes[1].bar(range(3), hc_w, color=PALETTE_HC, alpha=0.85, edgecolor='white', lw=0.3)
for i, (w, e) in enumerate(zip(hc_w, hc_e)):
    axes[1].text(i, w+0.01, f'{w*100:.1f}%\n{e:.0f}kWh', fontsize=5.5, ha='center', va='bottom')
axes[1].set_xticks(range(3)); axes[1].set_xticklabels(['Low PV','Mid','High'])
axes[1].set_ylim(0, 0.85)
axes[1].set_title('Hierarchical (Ward)\nOne dominant cluster', fontsize=8, fontweight='bold')

# DBSCAN
n_db = len(db_w)
bars = axes[2].bar(range(n_db), db_w, color=PALETTE_DB[:n_db], alpha=0.85, edgecolor='white', lw=0.3)
for i, (w, e) in enumerate(zip(db_w, db_e)):
    axes[2].text(i, w+0.01, f'{w*100:.1f}%\n{e:.0f}kWh', fontsize=5.5, ha='center', va='bottom')
axes[2].set_xticks(range(n_db)); axes[2].set_xticklabels(['Extreme\n↓0kWh','Low','Mid','High'][:n_db])
axes[2].set_ylim(0, 1.08)
axes[2].set_title(f'DBSCAN (eps=1.0, k={n_db})\nNear-degenerate', fontsize=8, fontweight='bold')
axes[2].annotate(f'+{res["dbscan"]["n_noise_points"]} noise points\n(unassigned)', xy=(0.5, 0.5),
                xytext=(n_db/2, 0.97), fontsize=5.5, ha='center', va='top', color=CR,
                arrowprops=dict(arrowstyle='->', color=CR, lw=0.5))

figA.suptitle('Cluster Weight Distributions', fontsize=10, fontweight='bold', x=0.02, ha='left')
save_fig(figA, 'cluster_A_weights'); plt.close(figA)

# ============================================================
# B: Typical day PV curves (3 methods)
# ============================================================
figB, axes = plt.subplots(1, 3, figsize=(7.5, 2.8), facecolor='white')
time_axis = np.arange(0, 24, 0.25)

for ax, pv_data, json_key, palette, n_cl in [
    (axes[0], pv_km, 'kmeans', PALETTE_KM, 3),
    (axes[1], pv_hc, 'hierarchical', PALETTE_HC, 3),
    (axes[2], pv_db, 'dbscan', PALETTE_DB[:len(pv_db)], len(pv_db)),
]:
    for i in range(n_cl):
        w = res[json_key]['clusters'][str(i)]['weight']
        ax.plot(time_axis, pv_data[i], lw=1.2, color=palette[i], label=f'TD{i} (w={w*100:.1f}%)')
    # Night shading
    for ns, ne in [(0, 6), (18, 24)]:
        ax.axvspan(ns, ne, alpha=0.04, color='navy')
    ax.set_xlim(0, 24)
    ax.set_xticks([0, 6, 12, 18, 24])
    ax.set_xlabel('Hour')
    ax.set_ylabel('PV power (kW)')
    ax.set_title({'kmeans':'K-means','hierarchical':'Hierarchical','dbscan':'DBSCAN'}[json_key], fontweight='bold')
    ax.legend(fontsize=5.5, loc='upper left')

figB.suptitle('Typical Day PV Curves by Clustering Method', fontsize=10, fontweight='bold', x=0.02, ha='left')
save_fig(figB, 'cluster_B_typical_curves'); plt.close(figB)

# ============================================================
# C: DBSCAN diagnostics — PCA scatter + cluster assignment
# ============================================================
from sklearn.cluster import DBSCAN
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from scipy.stats import skew, kurtosis

# Re-run DBSCAN feature extraction for scatter plot
df = pd.read_csv(r"D:\能源互联网综合实验\实验结果_v3\06_数据\Cleaned_Data_Zscore.csv")
df['Date'] = pd.to_datetime(df['接收时间']).dt.date
df['tp'] = df.groupby('Date').cumcount()
pv_wide = df.pivot(index='Date', columns='tp', values='fact_power')
X_pv = pv_wide.values; n_days = X_pv.shape[0]
daily_e = X_pv.sum(axis=1) * 0.25

feat = np.zeros((n_days, 8))
feat[:,0] = X_pv.sum(axis=1); feat[:,1] = X_pv.max(axis=1)
feat[:,2] = X_pv.mean(axis=1); feat[:,3] = X_pv.std(axis=1)
feat[:,4] = np.argmax(X_pv, axis=1)
mor = X_pv[:,24:48].sum(axis=1); aft = X_pv[:,48:72].sum(axis=1)
feat[:,5] = np.where(aft>0, mor/(aft+1e-10), 0)
feat[:,6] = np.array([skew(X_pv[i]) if X_pv[i].std()>0 else 0 for i in range(n_days)])
feat[:,7] = np.array([kurtosis(X_pv[i]) if X_pv[i].std()>0 else 0 for i in range(n_days)])
feat = np.nan_to_num(feat)
feat_scaled = StandardScaler().fit_transform(feat)
pca = PCA(n_components=2)
X_pca2 = pca.fit_transform(feat_scaled)

db = DBSCAN(eps=1.0, min_samples=3)
labels = db.fit_predict(pca.fit_transform(feat_scaled))
unique_lbl = sorted(set(labels) - {-1})

figC, ax = plt.subplots(figsize=(5.5, 4.5), facecolor='white')
colors_db = plt.cm.Set2(np.linspace(0, 1, max(len(unique_lbl), 3)))
for i, c in enumerate(unique_lbl):
    mask = labels == c
    ax.scatter(X_pca2[mask, 0], X_pca2[mask, 1], c=[colors_db[i]], s=12, alpha=0.6,
              label=f'Cluster {i} (n={mask.sum()})', edgecolors='white', lw=0.3)
noise_mask = labels == -1
if noise_mask.sum() > 0:
    ax.scatter(X_pca2[noise_mask, 0], X_pca2[noise_mask, 1], c='gray', s=8, alpha=0.3,
              marker='x', label=f'Noise (n={noise_mask.sum()})')
ax.set_xlabel(f'PC1 ({pca.explained_variance_ratio_[0]*100:.0f}%)')
ax.set_ylabel(f'PC2 ({pca.explained_variance_ratio_[1]*100:.0f}%)')
ax.set_title('DBSCAN Clusters in PCA Space (8 features → 2D)', fontweight='bold')
ax.legend(fontsize=6, loc='lower left', ncol=2)
# Annotation
ax.text(0.02, 0.97, f'eps=1.0, min_samples=3\n{len(unique_lbl)} clusters + {noise_mask.sum()} noise points\n'
        f'97.6% of days in one cluster',
        transform=ax.transAxes, fontsize=6, va='top',
        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=CG, alpha=0.85, lw=0.5))
save_fig(figC, 'cluster_C_dbscan_pca'); plt.close(figC)

# ============================================================
# D: Quality comparison — silhouette, variance ratio, extreme coverage
# ============================================================
sil_scores = [res['kmeans']['silhouette_score'],
              res['hierarchical']['silhouette_score'],
              res['dbscan']['silhouette_score_ex_noise']]
n_clusters = [3, 3, 4]
weights_entropy = []
for w_list in [km_w, hc_w, db_w]:
    w_arr = np.array(w_list); w_arr = w_arr[w_arr > 0]
    weights_entropy.append(-np.sum(w_arr * np.log(w_arr)) / np.log(len(w_arr)))

lowest_daily_e = [km_e[0], hc_e[0], db_e[0]]
extreme_coverage = [1 if e < 300 else 0 for e in lowest_daily_e]

figD, axes = plt.subplots(1, 3, figsize=(7.5, 2.5), facecolor='white')
methods = ['K-means', 'Hierarchical', 'DBSCAN']

# Silhouette + entropy
x = np.arange(3); w = 0.3
b1 = axes[0].bar(x - w/2, sil_scores, w, color=[C1, C2, C3], alpha=0.85, edgecolor='white', lw=0.3)
axes[0].set_xticks(x); axes[0].set_xticklabels(methods)
axes[0].set_ylabel('Silhouette score')
axes[0].set_title('Cluster Quality\n(higher = better)', fontsize=8, fontweight='bold')
for bar, val in zip(b1, sil_scores):
    axes[0].text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.01, f'{val:.3f}',
                fontsize=6.5, ha='center', va='bottom')

# Weight entropy (0=one cluster takes all, 1=perfectly even)
b2 = axes[1].bar(x, weights_entropy, w*2, color=[C1, C2, C3], alpha=0.85, edgecolor='white', lw=0.3)
axes[1].set_xticks(x); axes[1].set_xticklabels(methods)
axes[1].set_ylabel('Weight entropy')
axes[1].set_title('Weight Balance\n(1.0 = perfectly even)', fontsize=8, fontweight='bold')
for bar, val in zip(b2, weights_entropy):
    axes[1].text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.01, f'{val:.3f}',
                fontsize=6.5, ha='center', va='bottom')

# Lowest daily energy detected
b3 = axes[2].bar(x, lowest_daily_e, w*2, color=[C1, C2, C3], alpha=0.85, edgecolor='white', lw=0.3)
axes[2].set_xticks(x); axes[2].set_xticklabels(methods)
axes[2].set_ylabel('Min daily energy (kWh)')
axes[2].set_title('Lowest-PV Day Detected\n(lower = catches extremes)', fontsize=8, fontweight='bold')
for bar, val in zip(b3, lowest_daily_e):
    axes[2].text(bar.get_x()+bar.get_width()/2, bar.get_height()+20, f'{val:.0f}kWh',
                fontsize=6.5, ha='center', va='bottom')
axes[2].axhline(y=270, color=CR, lw=0.6, ls='--', alpha=0.5)
axes[2].text(2.5, 285, 'P5 reference\n270 kWh', fontsize=5.5, color=CR, ha='center')

figD.suptitle('Clustering Method Quality Comparison', fontsize=10, fontweight='bold', x=0.02, ha='left')
figD.text(0.02, 0.02, 'DBSCAN catches true 0-kWh extreme days but gives them 0.8% weight → optimizer ignores them. '
          'K-means weight entropy = 0.993 → nearly uniform → safest for sizing.',
          fontsize=5.5, color='#888')
save_fig(figD, 'cluster_D_quality'); plt.close(figD)

print('Done — 4 clustering comparison figures generated.')
