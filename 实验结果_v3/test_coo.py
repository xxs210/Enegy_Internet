from scipy.optimize import linprog
from scipy.sparse import coo_matrix
import pandas as pd
import numpy as np
import time
import sys
sys.path.insert(0, '.')
from bilevel_solver_v3_carbon import ESS_TYPE_LIST, SYSTEM_PARAMS, NUM_ESS_TYPES, COST_PER_SHORTAGE, COST_PER_CURTAILMENT, PRICE_BUY_96, PRICE_SELL_96, CARBON_EMISSION_FACTOR, CARBON_TAX_RATE, TIME_STEP_HOURS, GRID_SELL_PRICE

pv = pd.read_csv('typical_pv_kmeans.csv').values
load = pd.read_csv('typical_load_kmeans.csv').values

e_cap = {'LFP_Battery': 1053.77, 'VRB_Battery': 5.39, 'H2_FuelCell': 53.01, 'Supercapacitor': 0, 'Flywheel': 0}
p_cap = {'LFP_Battery': 263.77, 'VRB_Battery': 1.08, 'H2_FuelCell': 5.30, 'Supercapacitor': 85.87, 'Flywheel': 0}

N_T = 96
dt = TIME_STEP_HOURS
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

def idx_charge(a, t): return a * N_T + t
def idx_discharge(a, t): return n_charge + a * N_T + t
def idx_soc(a, t): return n_charge + n_discharge + a * N_T + t
def idx_curt(t): return n_charge + n_discharge + n_soc + t
def idx_short(t): return n_charge + n_discharge + n_soc + n_curt + t
def idx_buy(t): return n_charge + n_discharge + n_soc + n_curt + n_short + t
def idx_sell(t): return n_charge + n_discharge + n_soc + n_curt + n_short + n_buy + t

def solve_coo(td_index, e_cap_values, p_cap_values, p_grid_max, P_PV, P_LOAD, cb=None):
    c = np.zeros(N_VARS)
    for t in range(N_T):
        c[idx_short(t)] = COST_PER_SHORTAGE * dt
        c[idx_curt(t)] = COST_PER_CURTAILMENT * dt
        c[idx_buy(t)] = PRICE_BUY_96[t] * dt + CARBON_EMISSION_FACTOR * dt * CARBON_TAX_RATE
        c[idx_sell(t)] = -PRICE_SELL_96[t] * dt
    for a, (e_idx, ess) in enumerate(active_ess):
        for t in range(N_T):
            c[idx_charge(a, t)] = 0.01 * dt
            c[idx_discharge(a, t)] = 0.01 * dt

    ub_rows = []
    ub_cols = []
    ub_vals = []
    b_ub = []
    eq_rows = []
    eq_cols = []
    eq_vals = []
    b_eq = []

    ub_r = 0
    eq_r = 0

    for a, (e_idx, ess) in enumerate(active_ess):
        ec = e_cap_values[ess]
        pc = p_cap_values[ess]
        eta_ch = SYSTEM_PARAMS[ess]["EFFICIENCY_CHARGE"]
        eta_dis = SYSTEM_PARAMS[ess]["EFFICIENCY_DISCHARGE"]
        smin = SYSTEM_PARAMS[ess]["SOC_MIN"]
        smax = SYSTEM_PARAMS[ess]["SOC_MAX"]
        cr = SYSTEM_PARAMS[ess]["CHARGE_RATE_MAX"]
        dr = SYSTEM_PARAMS[ess]["DISCHARGE_RATE_MAX"]

        for t in range(N_T):
            ub_rows.append(ub_r); ub_cols.append(idx_charge(a, t)); ub_vals.append(1.0); b_ub.append(pc); ub_r += 1
            ub_rows.append(ub_r); ub_cols.append(idx_charge(a, t)); ub_vals.append(1.0); b_ub.append(ec * cr); ub_r += 1
            ub_rows.append(ub_r); ub_cols.append(idx_discharge(a, t)); ub_vals.append(1.0); b_ub.append(pc); ub_r += 1
            ub_rows.append(ub_r); ub_cols.append(idx_discharge(a, t)); ub_vals.append(1.0); b_ub.append(ec * dr); ub_r += 1
            ub_rows.append(ub_r); ub_cols.append(idx_soc(a, t)); ub_vals.append(1.0); b_ub.append(ec * smax); ub_r += 1
            ub_rows.append(ub_r); ub_cols.append(idx_soc(a, t)); ub_vals.append(-1.0); b_ub.append(-ec * smin); ub_r += 1

        eq_rows.append(eq_r); eq_cols.append(idx_soc(a, 0)); eq_vals.append(1.0)
        b_eq.append(ec * (smin + smax) / 2); eq_r += 1

        for t in range(1, N_T):
            eq_rows.append(eq_r); eq_cols.append(idx_soc(a, t)); eq_vals.append(1.0)
            eq_rows.append(eq_r); eq_cols.append(idx_soc(a, t-1)); eq_vals.append(-1.0)
            eq_rows.append(eq_r); eq_cols.append(idx_charge(a, t)); eq_vals.append(-eta_ch * dt)
            eq_rows.append(eq_r); eq_cols.append(idx_discharge(a, t)); eq_vals.append(1.0/eta_dis * dt)
            b_eq.append(0.0); eq_r += 1

    for t in range(N_T):
        ub_rows.append(ub_r); ub_cols.append(idx_buy(t)); ub_vals.append(1.0); b_ub.append(p_grid_max); ub_r += 1
        ub_rows.append(ub_r); ub_cols.append(idx_sell(t)); ub_vals.append(1.0); b_ub.append(p_grid_max); ub_r += 1

    if cb is not None:
        for t in range(N_T):
            ub_rows.append(ub_r); ub_cols.append(idx_buy(t)); ub_vals.append(CARBON_EMISSION_FACTOR * dt)
        b_ub.append(cb); ub_r += 1

    for t in range(N_T):
        P_pv = max(0.0, P_PV[td_index, t])
        P_load = P_LOAD[td_index, t]
        for a in range(n_active):
            eq_rows.append(eq_r); eq_cols.append(idx_discharge(a, t)); eq_vals.append(1.0)
            eq_rows.append(eq_r); eq_cols.append(idx_charge(a, t)); eq_vals.append(-1.0)
        eq_rows.append(eq_r); eq_cols.append(idx_buy(t)); eq_vals.append(1.0)
        eq_rows.append(eq_r); eq_cols.append(idx_sell(t)); eq_vals.append(-1.0)
        eq_rows.append(eq_r); eq_cols.append(idx_short(t)); eq_vals.append(1.0)
        eq_rows.append(eq_r); eq_cols.append(idx_curt(t)); eq_vals.append(-1.0)
        b_eq.append(P_load - P_pv); eq_r += 1

    A_ub = coo_matrix((ub_vals, (ub_rows, ub_cols)), shape=(ub_r, N_VARS))
    A_eq = coo_matrix((eq_vals, (eq_rows, eq_cols)), shape=(eq_r, N_VARS))

    result = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                     bounds=[(0, None)] * N_VARS, method='highs', options={'time_limit': 10})
    return result

r = solve_coo(0, e_cap, p_cap, 123.4, pv, load)

t0 = time.time()
N = 30
for i in range(N):
    solve_coo(0, e_cap, p_cap, 100, pv, load, cb=500)
t1 = time.time()
ms = (t1 - t0) / N * 1000

with open('speed_result.txt', 'w') as f:
    f.write(f"COO: success={r.success}, fun={r.fun:.2f}\n")
    f.write(f"COO: {N} solves: {t1-t0:.2f}s ({ms:.0f}ms/solve)\n")
    f.write(f"Est 40pop*30gen*3td=3600: {ms*3600/1000/60:.1f}min\n")
    f.write(f"Est 12 scenarios: {ms*3600*12/1000/3600:.1f}hours\n")
