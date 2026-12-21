import pandas as pd
import numpy as np
import random
from deap import base, creator, tools
import os
import sys
import time
import json
import warnings
warnings.filterwarnings('ignore')

os.environ["OMP_NUM_THREADS"] = "1"

ESS_TYPES = {
    "LFP_Battery": "LFP",
    "VRB_Battery": "VRB",
    "H2_FuelCell": "H2-FC",
    "Supercapacitor": "SC",
    "Flywheel": "FW"
}

SYSTEM_PARAMS = {
    "LFP_Battery": {
        "INV_COST_PER_KWH": 850, "INV_COST_PER_KW": 500,
        "OM_COST_PER_KWH_DAILY": 0.001, "REP_COST_RATIO": 0.8, "RES_VALUE_RATIO": 0.1,
        "LIFE_SPAN_YEARS": 10, "EFFICIENCY_CHARGE": 0.9, "EFFICIENCY_DISCHARGE": 0.9,
        "SOC_MIN": 0.2, "SOC_MAX": 0.9, "CHARGE_RATE_MAX": 0.5, "DISCHARGE_RATE_MAX": 0.5,
        "CYCLE_LIFE": 3000, "DOD_REF": 0.8,
        "AGING_COEFF": 0.0002,
    },
    "VRB_Battery": {
        "INV_COST_PER_KWH": 3800, "INV_COST_PER_KW": 1500,
        "OM_COST_PER_KWH_DAILY": 0.002, "REP_COST_RATIO": 0.7, "RES_VALUE_RATIO": 0.15,
        "LIFE_SPAN_YEARS": 15, "EFFICIENCY_CHARGE": 0.8, "EFFICIENCY_DISCHARGE": 0.8,
        "SOC_MIN": 0.1, "SOC_MAX": 0.95, "CHARGE_RATE_MAX": 0.2, "DISCHARGE_RATE_MAX": 0.2,
        "CYCLE_LIFE": 12000, "DOD_REF": 0.8,
        "AGING_COEFF": 0.00005,
    },
    "H2_FuelCell": {
        "INV_COST_PER_KWH": 5000, "INV_COST_PER_KW": 3000,
        "OM_COST_PER_KWH_DAILY": 0.005, "REP_COST_RATIO": 0.6, "RES_VALUE_RATIO": 0.05,
        "LIFE_SPAN_YEARS": 20, "EFFICIENCY_CHARGE": 0.6, "EFFICIENCY_DISCHARGE": 0.5,
        "SOC_MIN": 0.05, "SOC_MAX": 0.98, "CHARGE_RATE_MAX": 0.1, "DISCHARGE_RATE_MAX": 0.1,
        "CYCLE_LIFE": 5000, "DOD_REF": 0.9,
        "AGING_COEFF": 0.0001,
    },
    "Supercapacitor": {
        "INV_COST_PER_KWH": 10000, "INV_COST_PER_KW": 2000,
        "OM_COST_PER_KWH_DAILY": 0.0005, "REP_COST_RATIO": 0.9, "RES_VALUE_RATIO": 0.02,
        "LIFE_SPAN_YEARS": 20, "EFFICIENCY_CHARGE": 0.95, "EFFICIENCY_DISCHARGE": 0.95,
        "SOC_MIN": 0.01, "SOC_MAX": 0.99, "CHARGE_RATE_MAX": 10, "DISCHARGE_RATE_MAX": 10,
        "CYCLE_LIFE": 100000, "DOD_REF": 0.9,
        "AGING_COEFF": 0.000005,
    },
    "Flywheel": {
        "INV_COST_PER_KWH": 8000, "INV_COST_PER_KW": 2500,
        "OM_COST_PER_KWH_DAILY": 0.001, "REP_COST_RATIO": 0.75, "RES_VALUE_RATIO": 0.08,
        "LIFE_SPAN_YEARS": 20, "EFFICIENCY_CHARGE": 0.9, "EFFICIENCY_DISCHARGE": 0.9,
        "SOC_MIN": 0.1, "SOC_MAX": 0.9, "CHARGE_RATE_MAX": 5, "DISCHARGE_RATE_MAX": 5,
        "CYCLE_LIFE": 200000, "DOD_REF": 0.8,
        "AGING_COEFF": 0.000003,
    }
}

MICROGRID_LIFE_SPAN_YEARS = 20
TIME_STEP_HOURS = 0.25
COST_PER_SHORTAGE = 1000
COST_PER_CURTAILMENT = 0.1

ESS_TYPE_LIST = list(ESS_TYPES.keys())
NUM_ESS_TYPES = len(ESS_TYPE_LIST)

ESS_SEARCH_RANGES = {
    "LFP_Battery":     {"E_MAX": 6000, "P_MAX": 800},
    "VRB_Battery":     {"E_MAX": 2000, "P_MAX": 500},
    "H2_FuelCell":     {"E_MAX": 3000, "P_MAX": 800},
    "Supercapacitor":  {"E_MAX": 500,  "P_MAX": 200},
    "Flywheel":        {"E_MAX": 1000, "P_MAX": 400},
}

GRID_SEARCH_RANGE = {"P_GRID_MAX": 500}

GRID_INV_COST_PER_KW = 800
GRID_OM_COST_PER_YEAR = 10000

GRID_SELL_PRICE = 0.30

CARBON_EMISSION_FACTOR = 0.785
CARBON_TAX_RATE = 0.05

TOU_PRICES = {}
for h in range(24):
    if 23 <= h or h < 7:
        TOU_PRICES[h] = 0.35
    elif 7 <= h < 10:
        TOU_PRICES[h] = 0.70
    elif 10 <= h < 15:
        TOU_PRICES[h] = 1.20
    elif 15 <= h < 18:
        TOU_PRICES[h] = 0.70
    elif 18 <= h < 21:
        TOU_PRICES[h] = 1.50
    else:
        TOU_PRICES[h] = 0.35

PRICE_BUY_96 = []
PRICE_SELL_96 = []
for h in range(24):
    for q in range(4):
        PRICE_BUY_96.append(TOU_PRICES[h])
        PRICE_SELL_96.append(GRID_SELL_PRICE)


def compute_dynamic_lifespan(ess_type, e_cap, total_discharge_energy_daily):
    if e_cap <= 0 or total_discharge_energy_daily <= 0:
        return SYSTEM_PARAMS[ess_type]["LIFE_SPAN_YEARS"]

    usable_capacity = e_cap * (SYSTEM_PARAMS[ess_type]["SOC_MAX"] - SYSTEM_PARAMS[ess_type]["SOC_MIN"])
    if usable_capacity <= 0:
        return SYSTEM_PARAMS[ess_type]["LIFE_SPAN_YEARS"]

    daily_cycles = total_discharge_energy_daily / usable_capacity
    annual_cycles = daily_cycles * 365

    ref_cycle_life = SYSTEM_PARAMS[ess_type]["CYCLE_LIFE"]
    if annual_cycles <= 0:
        return SYSTEM_PARAMS[ess_type]["LIFE_SPAN_YEARS"]

    cycle_based_lifespan = ref_cycle_life / annual_cycles
    calendar_lifespan = SYSTEM_PARAMS[ess_type]["LIFE_SPAN_YEARS"]

    dynamic_lifespan = min(cycle_based_lifespan, calendar_lifespan)
    return max(0.5, dynamic_lifespan)


def compute_num_replacements(dynamic_lifespan):
    if dynamic_lifespan >= MICROGRID_LIFE_SPAN_YEARS:
        return 0
    n_repl = int(MICROGRID_LIFE_SPAN_YEARS / dynamic_lifespan)
    if MICROGRID_LIFE_SPAN_YEARS % dynamic_lifespan > 0:
        n_repl = max(0, n_repl - 1 + (1 if MICROGRID_LIFE_SPAN_YEARS / dynamic_lifespan > 1 else 0))
    return max(0, n_repl)


_LP_TEMPLATE_CACHE = {}


def _build_lp_template(active_ess_keys, n_active, N_T, dt, has_carbon_budget):
    from scipy.sparse import coo_matrix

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

    ub_rows = []
    ub_cols = []
    ub_vals = []
    ub_b_map = []
    eq_rows = []
    eq_cols = []
    eq_vals = []
    eq_b_map = []

    ub_r = 0
    eq_r = 0

    for a, ess in enumerate(active_ess_keys):
        sp = SYSTEM_PARAMS[ess]
        for t in range(N_T):
            ub_rows.append(ub_r); ub_cols.append(idx_charge(a, t)); ub_vals.append(1.0)
            ub_b_map.append(('p_cap', a)); ub_r += 1

            ub_rows.append(ub_r); ub_cols.append(idx_charge(a, t)); ub_vals.append(1.0)
            ub_b_map.append(('e_cap_cr', a)); ub_r += 1

            ub_rows.append(ub_r); ub_cols.append(idx_discharge(a, t)); ub_vals.append(1.0)
            ub_b_map.append(('p_cap', a)); ub_r += 1

            ub_rows.append(ub_r); ub_cols.append(idx_discharge(a, t)); ub_vals.append(1.0)
            ub_b_map.append(('e_cap_dr', a)); ub_r += 1

            ub_rows.append(ub_r); ub_cols.append(idx_soc(a, t)); ub_vals.append(1.0)
            ub_b_map.append(('e_cap_smax', a)); ub_r += 1

            ub_rows.append(ub_r); ub_cols.append(idx_soc(a, t)); ub_vals.append(-1.0)
            ub_b_map.append(('e_cap_smin', a)); ub_r += 1

        eq_rows.append(eq_r); eq_cols.append(idx_soc(a, 0)); eq_vals.append(1.0)
        eq_b_map.append(('soc_init', a)); eq_r += 1

        for t in range(1, N_T):
            eq_rows.append(eq_r); eq_cols.append(idx_soc(a, t)); eq_vals.append(1.0)
            eq_rows.append(eq_r); eq_cols.append(idx_soc(a, t-1)); eq_vals.append(-1.0)
            eq_rows.append(eq_r); eq_cols.append(idx_charge(a, t)); eq_vals.append(-sp["EFFICIENCY_CHARGE"] * dt)
            eq_rows.append(eq_r); eq_cols.append(idx_discharge(a, t)); eq_vals.append(1.0/sp["EFFICIENCY_DISCHARGE"] * dt)
            eq_b_map.append(('zero',)); eq_r += 1

    for t in range(N_T):
        ub_rows.append(ub_r); ub_cols.append(idx_buy(t)); ub_vals.append(1.0)
        ub_b_map.append(('p_grid',)); ub_r += 1

        ub_rows.append(ub_r); ub_cols.append(idx_sell(t)); ub_vals.append(1.0)
        ub_b_map.append(('p_grid',)); ub_r += 1

    if has_carbon_budget:
        for t in range(N_T):
            ub_rows.append(ub_r); ub_cols.append(idx_buy(t)); ub_vals.append(CARBON_EMISSION_FACTOR * dt)
        ub_b_map.append(('carbon_budget',)); ub_r += 1

    for t in range(N_T):
        for a in range(n_active):
            eq_rows.append(eq_r); eq_cols.append(idx_discharge(a, t)); eq_vals.append(1.0)
            eq_rows.append(eq_r); eq_cols.append(idx_charge(a, t)); eq_vals.append(-1.0)
        eq_rows.append(eq_r); eq_cols.append(idx_buy(t)); eq_vals.append(1.0)
        eq_rows.append(eq_r); eq_cols.append(idx_sell(t)); eq_vals.append(-1.0)
        eq_rows.append(eq_r); eq_cols.append(idx_short(t)); eq_vals.append(1.0)
        eq_rows.append(eq_r); eq_cols.append(idx_curt(t)); eq_vals.append(-1.0)
        eq_b_map.append(('power_balance', t)); eq_r += 1

    A_ub_templ = coo_matrix((ub_vals, (ub_rows, ub_cols)), shape=(ub_r, N_VARS)).tocsc()
    A_eq_templ = coo_matrix((eq_vals, (eq_rows, eq_cols)), shape=(eq_r, N_VARS)).tocsc()

    c_template = np.zeros(N_VARS)
    for t in range(N_T):
        c_template[idx_short(t)] = COST_PER_SHORTAGE * dt
        c_template[idx_curt(t)] = COST_PER_CURTAILMENT * dt
        c_template[idx_buy(t)] = PRICE_BUY_96[t] * dt + CARBON_EMISSION_FACTOR * dt * CARBON_TAX_RATE
        c_template[idx_sell(t)] = -PRICE_SELL_96[t] * dt
    for a, ess in enumerate(active_ess_keys):
        aging_coeff = SYSTEM_PARAMS[ess]["AGING_COEFF"]
        for t in range(N_T):
            c_template[idx_charge(a, t)] = (0.01 + aging_coeff) * dt
            c_template[idx_discharge(a, t)] = (0.01 + aging_coeff) * dt

    return {
        'A_ub': A_ub_templ, 'A_eq': A_eq_templ,
        'c_template': c_template,
        'ub_b_map': ub_b_map,
        'eq_b_map': eq_b_map,
        'N_VARS': N_VARS, 'n_active': n_active,
        'n_charge': n_charge, 'n_discharge': n_discharge, 'n_soc': n_soc,
        'n_curt': n_curt, 'n_short': n_short, 'n_buy': n_buy, 'n_sell': n_sell,
        'active_ess_keys': active_ess_keys,
        'idx_charge': idx_charge, 'idx_discharge': idx_discharge,
        'idx_soc': idx_soc, 'idx_curt': idx_curt, 'idx_short': idx_short,
        'idx_buy': idx_buy, 'idx_sell': idx_sell,
    }


def solve_inner_model(td_index, e_cap_values, p_cap_values, p_grid_max,
                      P_PV_typical, P_LOAD_typical,
                      carbon_budget_daily=None):
    from scipy.optimize import linprog

    N_T = 96
    dt = TIME_STEP_HOURS

    active_ess = [(i, ess) for i, ess in enumerate(ESS_TYPE_LIST)
                  if e_cap_values[ess] > 0.01 and p_cap_values[ess] > 0.01]
    n_active = len(active_ess)
    active_keys = tuple(ess for _, ess in active_ess)
    has_cb = carbon_budget_daily is not None
    cache_key = (active_keys, has_cb)

    if cache_key not in _LP_TEMPLATE_CACHE:
        _LP_TEMPLATE_CACHE[cache_key] = _build_lp_template(active_keys, n_active, N_T, dt, has_cb)

    tpl = _LP_TEMPLATE_CACHE[cache_key]

    e_cap_arr = [e_cap_values[ess] for ess in active_keys]
    p_cap_arr = [p_cap_values[ess] for ess in active_keys]

    b_ub = np.empty(len(tpl['ub_b_map']))
    for i, key in enumerate(tpl['ub_b_map']):
        if key[0] == 'p_cap':
            b_ub[i] = p_cap_arr[key[1]]
        elif key[0] == 'e_cap_cr':
            a = key[1]; b_ub[i] = e_cap_arr[a] * SYSTEM_PARAMS[active_keys[a]]["CHARGE_RATE_MAX"]
        elif key[0] == 'e_cap_dr':
            a = key[1]; b_ub[i] = e_cap_arr[a] * SYSTEM_PARAMS[active_keys[a]]["DISCHARGE_RATE_MAX"]
        elif key[0] == 'e_cap_smax':
            a = key[1]; b_ub[i] = e_cap_arr[a] * SYSTEM_PARAMS[active_keys[a]]["SOC_MAX"]
        elif key[0] == 'e_cap_smin':
            a = key[1]; b_ub[i] = -e_cap_arr[a] * SYSTEM_PARAMS[active_keys[a]]["SOC_MIN"]
        elif key[0] == 'p_grid':
            b_ub[i] = p_grid_max
        elif key[0] == 'carbon_budget':
            b_ub[i] = carbon_budget_daily

    b_eq = np.empty(len(tpl['eq_b_map']))
    for i, key in enumerate(tpl['eq_b_map']):
        if key[0] == 'soc_init':
            a = key[1]
            sp = SYSTEM_PARAMS[active_keys[a]]
            b_eq[i] = e_cap_arr[a] * (sp["SOC_MIN"] + sp["SOC_MAX"]) / 2
        elif key[0] == 'zero':
            b_eq[i] = 0.0
        elif key[0] == 'power_balance':
            t = key[1]
            b_eq[i] = P_LOAD_typical[td_index, t] - max(0.0, P_PV_typical[td_index, t])

    c = tpl['c_template'].copy()

    bounds = [(0, None)] * tpl['N_VARS']

    try:
        result = linprog(c, A_ub=tpl['A_ub'], b_ub=b_ub, A_eq=tpl['A_eq'], b_eq=b_eq,
                         bounds=bounds, method='highs', options={'time_limit': 2})
    except Exception:
        return 1e10, 1.0, 0.0, 0.0, {ess: 0.0 for ess in ESS_TYPE_LIST}, 0.0

    if result.success:
        x = result.x
        inner_cost = result.fun

        idx_short = tpl['idx_short']
        idx_buy = tpl['idx_buy']
        idx_sell = tpl['idx_sell']
        idx_discharge = tpl['idx_discharge']

        total_shortage_energy = sum(max(0.0, x[idx_short(t)]) * dt for t in range(N_T))
        total_load_energy = sum(P_LOAD_typical[td_index, t] * dt for t in range(N_T))
        ler = max(0.0, total_shortage_energy / total_load_energy) if total_load_energy > 0 else 0.0

        total_grid_buy_energy = sum(max(0.0, x[idx_buy(t)]) * dt for t in range(N_T))
        total_grid_sell_energy = sum(max(0.0, x[idx_sell(t)]) * dt for t in range(N_T))
        total_carbon = total_grid_buy_energy * CARBON_EMISSION_FACTOR

        per_ess_discharge = {ess: 0.0 for ess in ESS_TYPE_LIST}
        for a, (i, ess) in enumerate(active_ess):
            de = 0.0
            for t in range(N_T):
                de += max(0.0, x[idx_discharge(a, t)]) * dt
            per_ess_discharge[ess] = de
    else:
        inner_cost = 1e10
        ler = 1.0
        total_grid_buy_energy = 0.0
        total_grid_sell_energy = 0.0
        total_carbon = 0.0
        per_ess_discharge = {ess: 0.0 for ess in ESS_TYPE_LIST}

    return inner_cost, ler, total_grid_buy_energy, total_grid_sell_energy, per_ess_discharge, total_carbon


def run_optimization(method_name, pv_csv, load_csv, weights, output_dir,
                     population_size=40, generations=30, cxpb=0.7, mutpb=0.3,
                     ler_threshold=0.01, ler_penalty_base=1e8, ler_penalty_factor=5e7,
                     num_elite=3, carbon_budget_daily=None, use_dynamic_lifespan=True):
    P_PV_typical = pd.read_csv(pv_csv).values
    P_LOAD_typical = pd.read_csv(load_csv).values
    num_typical_days = P_PV_typical.shape[0]

    print(f"\n{'='*70}")
    print(f"  Phase3 - Battery Aging: {method_name}")
    print(f"  Dynamic Lifespan: {use_dynamic_lifespan}")
    print(f"{'='*70}")
    print(f"Typical days: {num_typical_days}")
    print(f"Weights: {weights}")
    if carbon_budget_daily is not None:
        print(f"Carbon budget: {carbon_budget_daily:.1f} kgCO2/day")
    print(f"Carbon tax: {CARBON_TAX_RATE} yuan/kgCO2")
    print(f"Aging model: Linear throughput degradation")
    for td in range(num_typical_days):
        total_pv = sum(max(0, P_PV_typical[td, tp]) * TIME_STEP_HOURS for tp in range(96))
        total_load = sum(P_LOAD_typical[td, tp] * TIME_STEP_HOURS for tp in range(96))
        print(f"  TD{td}: PV={total_pv:.1f}kWh, Load={total_load:.1f}kWh, "
              f"Gap={total_load - total_pv:.1f}kWh, W={weights.get(td, 0):.3f}")

    try:
        if hasattr(creator, 'FitnessMin'):
            del creator.FitnessMin
        if hasattr(creator, 'Individual'):
            del creator.Individual
    except AttributeError:
        pass

    creator.create("FitnessMin", base.Fitness, weights=(-1.0,))
    creator.create("Individual", list, fitness=creator.FitnessMin)

    toolbox = base.Toolbox()

    for i, ess_type in enumerate(ESS_TYPE_LIST):
        toolbox.register(f"attr_e_cap_{i}", random.uniform, 0, ESS_SEARCH_RANGES[ess_type]["E_MAX"])
    for i, ess_type in enumerate(ESS_TYPE_LIST):
        toolbox.register(f"attr_p_cap_{i}", random.uniform, 0, ESS_SEARCH_RANGES[ess_type]["P_MAX"])
    toolbox.register("attr_p_grid_max", random.uniform, 0, GRID_SEARCH_RANGE["P_GRID_MAX"])

    gene_generators = (
        list(getattr(toolbox, f"attr_e_cap_{i}") for i in range(NUM_ESS_TYPES)) +
        list(getattr(toolbox, f"attr_p_cap_{i}") for i in range(NUM_ESS_TYPES)) +
        [toolbox.attr_p_grid_max]
    )
    toolbox.register("individual", tools.initCycle, creator.Individual, gene_generators, n=1)
    toolbox.register("population", tools.initRepeat, list, toolbox.individual)

    def evaluate_individual(individual):
        e_cap_values = {ess_type: max(0.0, individual[i]) for i, ess_type in enumerate(ESS_TYPE_LIST)}
        p_cap_values = {ess_type: max(0.0, individual[i + NUM_ESS_TYPES]) for i, ess_type in enumerate(ESS_TYPE_LIST)}
        p_grid_max = max(0.0, individual[2 * NUM_ESS_TYPES])

        for ess_type in ESS_TYPE_LIST:
            max_rate = max(SYSTEM_PARAMS[ess_type]["CHARGE_RATE_MAX"],
                           SYSTEM_PARAMS[ess_type]["DISCHARGE_RATE_MAX"])
            if e_cap_values[ess_type] > 0 and p_cap_values[ess_type] > e_cap_values[ess_type] * max_rate:
                p_cap_values[ess_type] = e_cap_values[ess_type] * max_rate

        total_inv_cost = 0.0
        total_om_cost = 0.0
        total_rep_cost = 0.0
        total_res_value = 0.0
        total_running_cost = 0.0
        total_weighted_ler = 0.0

        for ess in ESS_TYPE_LIST:
            ess_inv = SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap_values[ess] + \
                      SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap_values[ess]
            total_inv_cost += ess_inv
            total_om_cost += SYSTEM_PARAMS[ess]["OM_COST_PER_KWH_DAILY"] * e_cap_values[ess] * 365 * MICROGRID_LIFE_SPAN_YEARS
            total_rep_cost += SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * ess_inv
            total_res_value += SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"] * ess_inv

        grid_inv = GRID_INV_COST_PER_KW * p_grid_max
        grid_om = GRID_OM_COST_PER_YEAR * MICROGRID_LIFE_SPAN_YEARS
        total_inv_cost += grid_inv
        total_om_cost += grid_om

        weighted_daily_discharge = {ess: 0.0 for ess in ESS_TYPE_LIST}

        if sum(e_cap_values.values()) > 0 or sum(p_cap_values.values()) > 0 or p_grid_max > 0:
            for td_index in range(num_typical_days):
                inner_cost, ler, _, _, discharge_dict, _ = solve_inner_model(
                    td_index, e_cap_values, p_cap_values, p_grid_max,
                    P_PV_typical, P_LOAD_typical,
                    carbon_budget_daily=carbon_budget_daily
                )
                w = weights.get(td_index, 0)
                total_running_cost += w * inner_cost
                total_weighted_ler += w * ler
                for ess in ESS_TYPE_LIST:
                    weighted_daily_discharge[ess] += w * discharge_dict.get(ess, 0.0)
        else:
            return (1e10,)

        if use_dynamic_lifespan:
            total_rep_cost = 0.0
            total_res_value = 0.0
            for ess in ESS_TYPE_LIST:
                ess_inv = SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap_values[ess] + \
                          SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap_values[ess]
                dyn_life = compute_dynamic_lifespan(ess, e_cap_values[ess], weighted_daily_discharge[ess])
                n_repl = compute_num_replacements(dyn_life)
                total_rep_cost += n_repl * SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * ess_inv

                remaining_life = MICROGRID_LIFE_SPAN_YEARS - n_repl * dyn_life
                if remaining_life > 0 and dyn_life > 0:
                    res_ratio = (remaining_life / dyn_life) * SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"]
                else:
                    res_ratio = 0.0
                total_res_value += res_ratio * ess_inv

        total_running_cost_lifetime = total_running_cost * 365 * MICROGRID_LIFE_SPAN_YEARS

        total_lcc = (total_inv_cost + total_om_cost + total_rep_cost
                     - total_res_value + total_running_cost_lifetime)

        if total_weighted_ler > ler_threshold:
            total_lcc += ler_penalty_base + ler_penalty_factor * (total_weighted_ler - ler_threshold)

        return (total_lcc,)

    toolbox.register("evaluate", evaluate_individual)

    def custom_mutate(individual, indpb=0.2):
        for i, ess_type in enumerate(ESS_TYPE_LIST):
            if random.random() < indpb:
                sigma_e = ESS_SEARCH_RANGES[ess_type]["E_MAX"] * 0.1
                individual[i] += random.gauss(0, sigma_e)
                individual[i] = max(0.0, min(individual[i], ESS_SEARCH_RANGES[ess_type]["E_MAX"]))
            if random.random() < indpb:
                sigma_p = ESS_SEARCH_RANGES[ess_type]["P_MAX"] * 0.1
                individual[i + NUM_ESS_TYPES] += random.gauss(0, sigma_p)
                individual[i + NUM_ESS_TYPES] = max(0.0, min(individual[i + NUM_ESS_TYPES], ESS_SEARCH_RANGES[ess_type]["P_MAX"]))
        if random.random() < indpb:
            sigma_g = GRID_SEARCH_RANGE["P_GRID_MAX"] * 0.1
            individual[2 * NUM_ESS_TYPES] += random.gauss(0, sigma_g)
            individual[2 * NUM_ESS_TYPES] = max(0.0, min(individual[2 * NUM_ESS_TYPES], GRID_SEARCH_RANGE["P_GRID_MAX"]))
        return (individual,)

    toolbox.register("mate", tools.cxBlend, alpha=0.5)
    toolbox.register("mutate", custom_mutate, indpb=0.2)
    toolbox.register("select", tools.selTournament, tournsize=3)

    pop = toolbox.population(n=population_size)
    stats = tools.Statistics(lambda ind: ind.fitness.values)
    stats.register("avg", np.mean)
    stats.register("min", np.min)
    hall_of_fame = tools.HallOfFame(num_elite)

    total_start_time = time.time()
    log_lines = []

    print(f"Pop={population_size}, Gen={generations}, Cx={cxpb}, Mut={mutpb}")
    print("Starting GA optimization with battery aging...")

    for gen in range(generations):
        gen_start_time = time.time()

        invalid_ind = [ind for ind in pop if not ind.fitness.valid]
        if invalid_ind:
            print(f"  Evaluating {len(invalid_ind)} individuals...")
            sys.stdout.flush()
            fitnesses = []
            for idx, ind in enumerate(invalid_ind):
                print(f"    Eval {idx+1}/{len(invalid_ind)}...", end=" ")
                sys.stdout.flush()
                fit = toolbox.evaluate(ind)
                fitnesses.append(fit)
                print(f"done (LCC={fit[0]:,.0f})")
                sys.stdout.flush()
            for ind, fit in zip(invalid_ind, fitnesses):
                ind.fitness.values = fit

        hall_of_fame.update(pop)
        record = stats.compile(pop)
        gen_time = time.time() - gen_start_time

        best_in_gen = tools.selBest(pop, 1)[0]
        feasible = best_in_gen.fitness.values[0] < ler_penalty_base
        p_grid_best = best_in_gen[2 * NUM_ESS_TYPES]
        log_line = (f"Gen {gen:3d} | Best LCC: {best_in_gen.fitness.values[0]:,.2f} | "
                    f"Avg: {record['avg']:,.2f} | GridMax: {p_grid_best:.1f}kW | "
                    f"{'OK' if feasible else 'INFEASIBLE'} | Time: {gen_time:.1f}s")
        print(log_line)
        log_lines.append(log_line)

        offspring = toolbox.select(pop, len(pop))
        offspring = list(map(toolbox.clone, offspring))

        for child1, child2 in zip(offspring[::2], offspring[1::2]):
            if random.random() < cxpb:
                toolbox.mate(child1, child2)
                del child1.fitness.values
                del child2.fitness.values

        for mutant in offspring:
            if random.random() < mutpb:
                toolbox.mutate(mutant)
                del mutant.fitness.values

        for elite in hall_of_fame:
            replaced = False
            for i, ind in enumerate(offspring):
                if not ind.fitness.valid:
                    offspring[i] = toolbox.clone(elite)
                    replaced = True
                    break
            if not replaced:
                worst_idx = max(range(len(offspring)),
                                key=lambda i: offspring[i].fitness.values[0] if offspring[i].fitness.valid else float('inf'))
                offspring[worst_idx] = toolbox.clone(elite)

        pop[:] = offspring

    total_time = time.time() - total_start_time
    print(f"\nOptimization done! Total time: {total_time:.1f}s ({total_time / 60:.1f}min)")

    best_individual = tools.selBest(pop, 1)[0]
    best_e_cap = {ess_type: max(0.0, best_individual[i]) for i, ess_type in enumerate(ESS_TYPE_LIST)}
    best_p_cap = {ess_type: max(0.0, best_individual[i + NUM_ESS_TYPES]) for i, ess_type in enumerate(ESS_TYPE_LIST)}
    best_p_grid_max = max(0.0, best_individual[2 * NUM_ESS_TYPES])

    for ess_type in ESS_TYPE_LIST:
        max_rate = max(SYSTEM_PARAMS[ess_type]["CHARGE_RATE_MAX"],
                       SYSTEM_PARAMS[ess_type]["DISCHARGE_RATE_MAX"])
        if best_e_cap[ess_type] > 0 and best_p_cap[ess_type] > best_e_cap[ess_type] * max_rate:
            best_p_cap[ess_type] = best_e_cap[ess_type] * max_rate

    best_lcc = evaluate_individual(best_individual)[0]

    final_weighted_ler = 0.0
    per_day_ler = {}
    per_day_grid_buy = {}
    per_day_grid_sell = {}
    per_day_carbon = {}
    weighted_daily_discharge = {ess: 0.0 for ess in ESS_TYPE_LIST}

    for td_index in range(num_typical_days):
        _, ler, grid_buy, grid_sell, discharge_dict, carbon = solve_inner_model(
            td_index, best_e_cap, best_p_cap, best_p_grid_max,
            P_PV_typical, P_LOAD_typical,
            carbon_budget_daily=carbon_budget_daily
        )
        w = weights.get(td_index, 0)
        final_weighted_ler += w * ler
        per_day_ler[td_index] = ler
        per_day_grid_buy[td_index] = grid_buy
        per_day_grid_sell[td_index] = grid_sell
        per_day_carbon[td_index] = carbon
        for ess in ESS_TYPE_LIST:
            weighted_daily_discharge[ess] += w * discharge_dict.get(ess, 0.0)

    ess_lifespan_info = {}
    for ess in ESS_TYPE_LIST:
        if use_dynamic_lifespan:
            dyn_life = compute_dynamic_lifespan(ess, best_e_cap[ess], weighted_daily_discharge[ess])
            n_repl = compute_num_replacements(dyn_life)
        else:
            dyn_life = SYSTEM_PARAMS[ess]["LIFE_SPAN_YEARS"]
            n_repl = 1 if dyn_life < MICROGRID_LIFE_SPAN_YEARS else 0
        annual_cycles = (weighted_daily_discharge[ess] * 365 /
                        (best_e_cap[ess] * (SYSTEM_PARAMS[ess]["SOC_MAX"] - SYSTEM_PARAMS[ess]["SOC_MIN"]))
                        if best_e_cap[ess] > 0 else 0)
        ess_lifespan_info[ess] = {
            "dynamic_lifespan_years": dyn_life,
            "annual_cycles": annual_cycles,
            "num_replacements": n_repl,
            "daily_discharge_kwh": weighted_daily_discharge[ess],
        }

    total_inv = sum(SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * best_e_cap[ess] +
                    SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * best_p_cap[ess] for ess in ESS_TYPE_LIST)
    total_inv += GRID_INV_COST_PER_KW * best_p_grid_max
    total_om = sum(SYSTEM_PARAMS[ess]["OM_COST_PER_KWH_DAILY"] * best_e_cap[ess]
                   for ess in ESS_TYPE_LIST) * 365 * MICROGRID_LIFE_SPAN_YEARS
    total_om += GRID_OM_COST_PER_YEAR * MICROGRID_LIFE_SPAN_YEARS

    if use_dynamic_lifespan:
        total_rep = 0.0
        total_res = 0.0
        for ess in ESS_TYPE_LIST:
            ess_inv = SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * best_e_cap[ess] + \
                      SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * best_p_cap[ess]
            n_repl = ess_lifespan_info[ess]["num_replacements"]
            total_rep += n_repl * SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * ess_inv
            dyn_life = ess_lifespan_info[ess]["dynamic_lifespan_years"]
            remaining_life = MICROGRID_LIFE_SPAN_YEARS - n_repl * dyn_life
            if remaining_life > 0 and dyn_life > 0:
                res_ratio = (remaining_life / dyn_life) * SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"]
            else:
                res_ratio = 0.0
            total_res += res_ratio * ess_inv
    else:
        total_rep = sum(SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * (
            SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * best_e_cap[ess] +
            SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * best_p_cap[ess]) for ess in ESS_TYPE_LIST)
        total_res = sum(SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"] * (
            SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * best_e_cap[ess] +
            SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * best_p_cap[ess]) for ess in ESS_TYPE_LIST)

    total_running_daily = 0.0
    total_annual_buy_kwh = 0.0
    total_annual_sell_kwh = 0.0
    total_annual_carbon = 0.0
    for td_index in range(num_typical_days):
        inner_cost, _, gb, gs, _, carbon = solve_inner_model(
            td_index, best_e_cap, best_p_cap, best_p_grid_max,
            P_PV_typical, P_LOAD_typical,
            carbon_budget_daily=carbon_budget_daily
        )
        w = weights.get(td_index, 0)
        total_running_daily += w * inner_cost
        total_annual_buy_kwh += w * gb
        total_annual_sell_kwh += w * gs
        total_annual_carbon += w * carbon

    total_running_lifetime = total_running_daily * 365 * MICROGRID_LIFE_SPAN_YEARS
    annual_buy_kwh = total_annual_buy_kwh * 365
    annual_sell_kwh = total_annual_sell_kwh * 365
    annual_carbon_tons = total_annual_carbon * 365 / 1000.0

    result = {
        "method": method_name,
        "carbon_budget_daily": carbon_budget_daily,
        "use_dynamic_lifespan": use_dynamic_lifespan,
        "carbon_tax_rate": CARBON_TAX_RATE,
        "num_typical_days": num_typical_days,
        "weights": weights,
        "lcc": best_lcc,
        "weighted_ler": final_weighted_ler,
        "per_day_ler": per_day_ler,
        "per_day_grid_buy": per_day_grid_buy,
        "per_day_grid_sell": per_day_grid_sell,
        "per_day_carbon": per_day_carbon,
        "e_cap": best_e_cap,
        "p_cap": best_p_cap,
        "p_grid_max": best_p_grid_max,
        "ess_lifespan_info": ess_lifespan_info,
        "cost_breakdown": {
            "investment": total_inv,
            "om": total_om,
            "replacement": total_rep,
            "residual": total_res,
            "running_daily": total_running_daily,
            "running_lifetime": total_running_lifetime,
            "grid_annual_buy_kwh": annual_buy_kwh,
            "grid_annual_sell_kwh": annual_sell_kwh,
            "annual_carbon_tons": annual_carbon_tons,
        },
        "total_time": total_time,
        "log": log_lines,
    }

    print(f"\n--- {method_name} Results (Aging={'Dynamic' if use_dynamic_lifespan else 'Fixed'}) ---")
    print(f"LCC: {best_lcc:,.2f}")
    print(f"Weighted LER: {final_weighted_ler * 100:.4f}%")
    print(f"Grid Max: {best_p_grid_max:.1f} kW")
    print(f"Annual Carbon: {annual_carbon_tons:.1f} tCO2")
    for ess in ESS_TYPE_LIST:
        info = ess_lifespan_info[ess]
        if best_e_cap[ess] > 0:
            print(f"  {ESS_TYPES[ess]}: Life={info['dynamic_lifespan_years']:.1f}yr, "
                  f"Cycles/yr={info['annual_cycles']:.0f}, Repl={info['num_replacements']}, "
                  f"Discharge/day={info['daily_discharge_kwh']:.1f}kWh")
    for td, ler_val in per_day_ler.items():
        print(f"  TD{td}: LER={ler_val * 100:.4f}%, Buy={per_day_grid_buy[td]:.1f}kWh, "
              f"Sell={per_day_grid_sell[td]:.1f}kWh, CO2={per_day_carbon[td]:.1f}kg, W={weights.get(td, 0):.3f}")
    print(f"Cost: Inv={total_inv:,.0f}, OM={total_om:,.0f}, Rep={total_rep:,.0f}, "
          f"Res={total_res:,.0f}, Run(daily)={total_running_daily:,.2f}, Run(lifetime)={total_running_lifetime:,.0f}")
    print(f"Grid: AnnualBuy={annual_buy_kwh:,.1f}kWh, AnnualSell={annual_sell_kwh:,.1f}kWh")
    print(f"{'ESS':<16} {'E(kWh)':>12} {'P(kW)':>12} {'C-rate':>8} {'Life(yr)':>10} {'Repl':>6}")
    print("-" * 68)
    for ess_type in ESS_TYPE_LIST:
        e = best_e_cap[ess_type]
        p = best_p_cap[ess_type]
        crate = p / e if e > 0 else 0
        info = ess_lifespan_info[ess_type]
        print(f"{ESS_TYPES[ess_type]:<14} {e:>12.2f} {p:>12.2f} {crate:>8.3f} "
              f"{info['dynamic_lifespan_years']:>10.1f} {info['num_replacements']:>6}")
    print(f"{'Grid':<14} {'':>12} {best_p_grid_max:>12.2f}")

    method_dir = os.path.join(output_dir, method_name)
    os.makedirs(method_dir, exist_ok=True)

    aging_label = "dynamic" if use_dynamic_lifespan else "fixed"
    cb_suffix = f"_cb{carbon_budget_daily:.0f}" if carbon_budget_daily else "_nocb"
    suffix = f"_phase3_{aging_label}{cb_suffix}"

    with open(os.path.join(method_dir, f"results{suffix}.txt"), "w", encoding="utf-8") as f:
        f.write(f"Method: {method_name}\n")
        f.write(f"Phase: 3 (Battery Aging)\n")
        f.write(f"Aging Model: {'Dynamic Lifespan' if use_dynamic_lifespan else 'Fixed Lifespan'}\n")
        f.write(f"Carbon Budget Daily: {carbon_budget_daily} kgCO2\n")
        f.write(f"Carbon Tax Rate: {CARBON_TAX_RATE} yuan/kgCO2\n")
        f.write(f"Emission Factor: {CARBON_EMISSION_FACTOR} kgCO2/kWh\n")
        f.write(f"Typical days: {num_typical_days}\n")
        f.write(f"Weights: {weights}\n\n")
        f.write(f"Best LCC: {best_lcc:,.2f}\n")
        f.write(f"Weighted LER: {final_weighted_ler * 100:.4f}%\n")
        f.write(f"Grid Max: {best_p_grid_max:.1f} kW\n")
        f.write(f"Annual Carbon: {annual_carbon_tons:.1f} tCO2\n\n")
        for ess in ESS_TYPE_LIST:
            info = ess_lifespan_info[ess]
            if best_e_cap[ess] > 0:
                f.write(f"  {ESS_TYPES[ess]}: Life={info['dynamic_lifespan_years']:.1f}yr, "
                        f"Cycles/yr={info['annual_cycles']:.0f}, Repl={info['num_replacements']}, "
                        f"Discharge/day={info['daily_discharge_kwh']:.1f}kWh\n")
        f.write(f"\n")
        for td, ler_val in per_day_ler.items():
            f.write(f"  TD{td}: LER={ler_val * 100:.4f}%, Buy={per_day_grid_buy[td]:.1f}kWh, "
                    f"Sell={per_day_grid_sell[td]:.1f}kWh, CO2={per_day_carbon[td]:.1f}kg, "
                    f"W={weights.get(td, 0):.3f}\n")
        f.write(f"\nCost breakdown:\n")
        f.write(f"  Investment: {total_inv:,.0f}\n")
        f.write(f"  O&M: {total_om:,.0f}\n")
        f.write(f"  Replacement: {total_rep:,.0f}\n")
        f.write(f"  Residual: {total_res:,.0f}\n")
        f.write(f"  Running(daily): {total_running_daily:,.2f}\n")
        f.write(f"  Running(lifetime): {total_running_lifetime:,.0f}\n")
        f.write(f"  Grid Annual Buy: {annual_buy_kwh:,.1f} kWh\n")
        f.write(f"  Grid Annual Sell: {annual_sell_kwh:,.1f} kWh\n")
        f.write(f"  Annual Carbon: {annual_carbon_tons:.1f} tCO2\n\n")
        f.write(f"{'ESS':<16} {'E(kWh)':>12} {'P(kW)':>12} {'C-rate':>8} {'Life(yr)':>10} {'Repl':>6}\n")
        f.write("-" * 68 + "\n")
        for ess_type in ESS_TYPE_LIST:
            e = best_e_cap[ess_type]
            p = best_p_cap[ess_type]
            crate = p / e if e > 0 else 0
            info = ess_lifespan_info[ess_type]
            f.write(f"{ESS_TYPES[ess_type]:<14} {e:>12.2f} {p:>12.2f} {crate:>8.3f} "
                    f"{info['dynamic_lifespan_years']:>10.1f} {info['num_replacements']:>6}\n")
        f.write(f"{'Grid':<14} {'':>12} {best_p_grid_max:>12.2f}\n")
        f.write(f"\nGA params: Pop={population_size}, Gen={generations}\n")
        f.write(f"Total time: {total_time:.1f}s ({total_time / 60:.1f}min)\n")

    with open(os.path.join(method_dir, f"log{suffix}.txt"), "w", encoding="utf-8") as f:
        for line in log_lines:
            f.write(line + "\n")

    for i in range(NUM_ESS_TYPES):
        try:
            delattr(toolbox, f"attr_e_cap_{i}")
            delattr(toolbox, f"attr_p_cap_{i}")
        except AttributeError:
            pass

    return result


if __name__ == "__main__":
    OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = OUTPUT_DIR

    with open(os.path.join(DATA_DIR, "clustering_weights.json"), "r") as f:
        weights_data = json.load(f)

    all_results = []

    for aging_mode in [False, True]:
        aging_label = "Dynamic" if aging_mode else "Fixed"
        print(f"\n{'#'*70}")
        print(f"#  Aging Model: {aging_label}")
        print(f"{'#'*70}")

        for method_info in [
            {"name": "K-means", "key": "kmeans"},
            {"name": "Hierarchical", "key": "hierarchical"},
            {"name": "DBSCAN", "key": "dbscan"},
        ]:
            pv_csv = os.path.join(DATA_DIR, f"typical_pv_{method_info['key']}.csv")
            load_csv = os.path.join(DATA_DIR, f"typical_load_{method_info['key']}.csv")
            weights = {int(k): v for k, v in weights_data[method_info["key"]].items()}

            if not os.path.exists(pv_csv):
                print(f"Skip {method_info['name']}: data file not found")
                continue

            result = run_optimization(
                method_name=method_info["name"],
                pv_csv=pv_csv,
                load_csv=load_csv,
                weights=weights,
                output_dir=OUTPUT_DIR,
                population_size=20,
                generations=20,
                carbon_budget_daily=500,
                use_dynamic_lifespan=aging_mode,
            )
            all_results.append(result)

    print("\n" + "=" * 80)
    print("  Phase3 - Battery Aging: Fixed vs Dynamic Lifespan Comparison")
    print("=" * 80)

    print(f"\n{'Aging':<10} {'Method':<14} {'LCC':>14} {'LER':>10} {'GridMax':>10} {'CO2(t/yr)':>10}")
    print("-" * 70)
    for r in all_results:
        aging_label = "Dynamic" if r["use_dynamic_lifespan"] else "Fixed"
        cb = r["cost_breakdown"]
        print(f"{aging_label:<10} {r['method']:<14} {r['lcc']:>14,.2f} {r['weighted_ler'] * 100:>9.4f}% "
              f"{r['p_grid_max']:>10.1f} "
              f"{cb['annual_carbon_tons']:>10.1f}")

    print(f"\n{'Aging':<10} {'Method':<14} {'LFP_life':>10} {'LFP_repl':>10} {'VRB_life':>10} {'H2_life':>10}")
    print("-" * 68)
    for r in all_results:
        aging_label = "Dynamic" if r["use_dynamic_lifespan"] else "Fixed"
        info = r["ess_lifespan_info"]
        print(f"{aging_label:<10} {r['method']:<14} "
              f"{info['LFP_Battery']['dynamic_lifespan_years']:>10.1f} "
              f"{info['LFP_Battery']['num_replacements']:>10} "
              f"{info['VRB_Battery']['dynamic_lifespan_years']:>10.1f} "
              f"{info['H2_FuelCell']['dynamic_lifespan_years']:>10.1f}")

    comparison = {"phase": "3_battery_aging", "scenarios": []}
    for r in all_results:
        comparison["scenarios"].append({
            "use_dynamic_lifespan": r["use_dynamic_lifespan"],
            "method": r["method"],
            "lcc": r["lcc"],
            "weighted_ler": r["weighted_ler"],
            "e_cap": r["e_cap"],
            "p_cap": r["p_cap"],
            "p_grid_max": r["p_grid_max"],
            "cost_breakdown": r["cost_breakdown"],
            "ess_lifespan_info": r["ess_lifespan_info"],
            "total_time": r["total_time"],
        })

    with open(os.path.join(OUTPUT_DIR, "phase3_comparison.json"), "w", encoding="utf-8") as f:
        json.dump(comparison, f, indent=2, ensure_ascii=False, default=str)
    print(f"\nResults saved: phase3_comparison.json")
