from bilevel_solver_v3_carbon import solve_inner_model, ESS_TYPE_LIST, SYSTEM_PARAMS, NUM_ESS_TYPES
from scipy.optimize import linprog
import pandas as pd
import numpy as np
import time

pv = pd.read_csv('typical_pv_kmeans.csv').values
load = pd.read_csv('typical_load_kmeans.csv').values

e_cap = {'LFP_Battery': 1053.77, 'VRB_Battery': 5.39, 'H2_FuelCell': 53.01, 'Supercapacitor': 0, 'Flywheel': 0}
p_cap = {'LFP_Battery': 263.77, 'VRB_Battery': 1.08, 'H2_FuelCell': 5.30, 'Supercapacitor': 85.87, 'Flywheel': 0}

N_T = 96
dt = 0.25
active_ess = [(i, ess) for i, ess in enumerate(ESS_TYPE_LIST) if e_cap[ess] > 0.01 and p_cap[ess] > 0.01]
n_active = len(active_ess)

n_charge = n_active * N_T
n_discharge = n_active * N_T
n_soc = n_active * N_T
n_curt = N_T
n_short = N_T
n_buy = N_T
n_sell = N_T
N_VARS = n_charge + n_discharge + n_soc + n_curt + n_short + n_buy + n_sell

print(f"Active ESS: {n_active}, N_VARS: {N_VARS}")

def idx_charge(a, t): return a * N_T + t
def idx_discharge(a, t): return n_charge + a * N_T + t
def idx_soc(a, t): return n_charge + n_discharge + a * N_T + t
def idx_curt(t): return n_charge + n_discharge + n_soc + t
def idx_short(t): return n_charge + n_discharge + n_soc + n_curt + t
def idx_buy(t): return n_charge + n_discharge + n_soc + n_curt + n_short + t
def idx_sell(t): return n_charge + n_discharge + n_soc + n_curt + n_short + n_buy + t

def solve_dense(td_index, e_cap_values, p_cap_values, p_grid_max, P_PV, P_LOAD, cb=None):
    c = np.zeros(N_VARS)
    for t in range(N_T):
        c[idx_short(t)] = 1000 * dt
        c[idx_curt(t)] = 0.1 * dt
        c[idx_buy(t)] = 0.35 * dt + 0.785 * dt * 0.05
        c[idx_sell(t)] = -0.30 * dt
    for a, (e_idx, ess) in enumerate(active_ess):
        for t in range(N_T):
            c[idx_charge(a, t)] = 0.01 * dt
            c[idx_discharge(a, t)] = 0.01 * dt

    A_ub = []
    b_ub = []
    A_eq = []
    b_eq = []

    for a, (e_idx, ess) in enumerate(active_ess):
        e_cap = e_cap_values[ess]
        p_cap = p_cap_values[ess]
        eta_ch = SYSTEM_PARAMS[ess]["EFFICIENCY_CHARGE"]
        eta_dis = SYSTEM_PARAMS[ess]["EFFICIENCY_DISCHARGE"]
        soc_min = SYSTEM_PARAMS[ess]["SOC_MIN"]
        soc_max = SYSTEM_PARAMS[ess]["SOC_MAX"]
        cr_max = SYSTEM_PARAMS[ess]["CHARGE_RATE_MAX"]
        dr_max = SYSTEM_PARAMS[ess]["DISCHARGE_RATE_MAX"]

        for t in range(N_T):
            row = np.zeros(N_VARS)
            row[idx_charge(a, t)] = 1.0; A_ub.append(row); b_ub.append(p_cap)
            row = np.zeros(N_VARS)
            row[idx_charge(a, t)] = 1.0; A_ub.append(row); b_ub.append(e_cap * cr_max)
            row = np.zeros(N_VARS)
            row[idx_discharge(a, t)] = 1.0; A_ub.append(row); b_ub.append(p_cap)
            row = np.zeros(N_zeros)
            row[idx_discharge(a, t)] = 1.0; A_ub.append(row); b_ub.append(e_cap * dr_max)
            row = np.zeros(N_VARS)
            row[idx_soc(a, t)] = 1.0; A_ub.append(row); b_ub.append(e_cap * soc_max)
            row = np.zeros(N_VARS)
            row[idx_soc(a, t)] = -1.0; A_ub.append(row); b_ub.append(-e_cap * soc_min)

        row = np.zeros(N_VARS)
        row[idx_soc(a, 0)] = 1.0; A_eq.append(row); b_eq.append(e_cap * (soc_min + soc_max) / 2)

        for t in range(1, N_T):
            row = np.zeros(N_VARS)
            row[idx_soc(a, t)] = 1.0
            row[idx_soc(a, t - 1)] = -1.0
            row[idx_charge(a, t)] = -eta_ch * dt
            row[idx_discharge(a, t)] = 1.0 / eta_dis * dt
            A_eq.append(row); b_eq.append(0.0)

    for t in range(N_T):
        row = np.zeros(N_VARS); row[idx_buy(t)] = 1.0; A_ub.append(row); b_ub.append(p_grid_max)
        row = np.zeros(N_VARS); row[idx_sell(t)] = 1.0; A_ub.append(row); b_ub.append(p_grid_max)

    if cb is not None:
        row = np.zeros(N_VARS)
        for t in range(N_T):
            row[idx_buy(t)] = 0.785 * dt
        A_ub.append(row); b_ub.append(cb)

    for t in range(N_T):
        P_pv = max(0.0, P_PV[td_index, t])
        P_load = P_LOAD[td_index, t]
        row = np.zeros(N_VARS)
        for a in range(n_active):
            row[idx_discharge(a, t)] = 1.0
            row[idx_charge(a, t)] = -1.0
        row[idx_buy(t)] = 1.0; row[idx_sell(t)] = -1.0
        row[idx_short(t)] = 1.0; row[idx_curt(t)] = -1.0
        A_eq.append(row); b_eq.append(P_load - P_pv)

    result = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                     bounds=[(0, None)] * N_VARS, method='highs', options={'time_limit': 10})
    return result

t0 = time.time()
N = 30
for i in range(N):
    solve_dense(0, e_cap, p_cap, 100, pv, load, cb=500)
t1 = time.time()
ms = (t1 - t0) / N * 1000
with open('speed_result.txt', 'w') as f:
    f.write(f"Dense: {N} solves: {t1-t0:.2f}s ({ms:.0f}ms/solve)\n")
    f.write(f"Est 40pop*30gen*3td=3600: {ms*3600/1000/60:.1f}min\n")
