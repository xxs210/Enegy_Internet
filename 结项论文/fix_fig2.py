"""Fix fig2_cost_breakdown: 标题和图例不再重叠"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import json, os

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "Arial", "DejaVu Sans"],
    "font.size": 8, "axes.unicode_minus": False,
    "axes.spines.right": False, "axes.spines.top": False,
    "axes.linewidth": 0.8, "legend.frameon": False,
    "figure.dpi": 150, "savefig.dpi": 300, "savefig.bbox": "tight",
})

DATA = 'D:/能源互联网综合实验/实验重新设计/04_运行日志'
C_BARS = ['#3A7CA5', '#D67B2D', '#5A9E6F', '#C44E52', '#937860']

def load_json(fp):
    for enc in ['utf-8', 'gbk', 'gb2312', 'cp936']:
        try:
            with open(fp, 'r', encoding=enc) as f: return json.load(f)
        except: continue
    raise ValueError(f"Cannot decode {fp}")

# Load data
p1 = load_json(os.path.join(DATA, 'phase1_island/result.json'))
p2 = load_json(os.path.join(DATA, 'phase2_grid/result.json'))
p3 = load_json(os.path.join(DATA, 'phase3_carbon/carbon_comparison.json'))

scenarios = ['孤岛运行', '并网运行', '无碳预算', 'CB=800', 'CB=500', 'CB=300']

cb_p1 = p1['cost_breakdown']; cb_p2 = p2['cost_breakdown']
p3_keys = ['无碳预算', 'CB=800', 'CB=500', 'CB=300']

inv_vals = [cb_p1['INV']/1e4]; om_vals = [cb_p1['OM']/1e4]
rep_vals = [cb_p1['REP']/1e4]; res_vals = [-cb_p1['RES']/1e4]
run_vals = [cb_p1['RUN']/1e4]

inv_vals.append(cb_p2['INV']/1e4); om_vals.append(cb_p2['OM']/1e4)
rep_vals.append(cb_p2['REP']/1e4); res_vals.append(-cb_p2['RES']/1e4)
run_vals.append(cb_p2['RUN']/1e4)

for k in p3_keys:
    r = p3[k]
    inv_vals.append(r['inv']/1e4); om_vals.append(r['om']/1e4)
    rep_vals.append(r['rep']/1e4); res_vals.append(-r['res']/1e4)
    run_vals.append(r['run']/1e4)

fig, ax = plt.subplots(figsize=(9, 4))
x = np.arange(len(scenarios)); width = 0.55; bottom = np.zeros(len(scenarios))

components = [
    (inv_vals, 'INV 投资', C_BARS[0]),
    (om_vals,  'OM 运维',  C_BARS[1]),
    (rep_vals, 'REP 更换', C_BARS[2]),
    (res_vals, 'RES 残值', C_BARS[3]),
    (run_vals, 'RUN 运行', C_BARS[4]),
]
for vals, label, color in components:
    ax.barh(x, vals, width, left=bottom, color=color, label=label, edgecolor='white', linewidth=0.3)
    bottom = bottom + np.array(vals)

totals = [sum(x) for x in zip(inv_vals, om_vals, rep_vals, res_vals, run_vals)]
for i, total in enumerate(totals):
    ax.text(total + 5, i, f'{total:.0f}万', va='center', fontsize=7)

ax.set_yticks(x); ax.set_yticklabels(scenarios)
ax.set_xlabel('LCC (万元)')
ax.set_title('各场景全寿命周期成本分解', fontweight='bold', fontsize=11, pad=18)
ax.legend(ncols=1, loc='center left', bbox_to_anchor=(1.02, 0.5), fontsize=7.5)

plt.tight_layout(rect=[0, 0, 0.82, 1])
out = 'D:/能源互联网综合实验/结项论文/figures_v4/fig2_cost_breakdown_fixed.png'
fig.savefig(out, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
plt.close()
print(f'Saved: {out}')
