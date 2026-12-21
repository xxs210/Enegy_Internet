import sys, os, time
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import optimization_model
from bilevel_solver import toolbox, evaluate_individual, ESS_SEARCH_RANGES, ESS_TYPE_LIST

ind = toolbox.individual()
start = time.time()
try:
    result = evaluate_individual(ind)
    elapsed = time.time() - start
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_test.log"), "w", encoding="utf-8") as f:
        f.write(f"LCC={result[0]:,.2f}\nelapsed={elapsed:.1f}s\nSUCCESS\n")
except Exception as e:
    import traceback
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_test.log"), "w", encoding="utf-8") as f:
        f.write(f"ERROR: {type(e).__name__}: {e}\n{traceback.format_exc()}")
