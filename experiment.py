import io
import random
import time
from contextlib import redirect_stdout

import ga_timetable as ga

POP_SIZES = [20, 50, 100, 200]
SEEDS = [1, 2, 3, 4, 5]

print(f"{'Pop':>5} | {'Avg gens':>8} | {'Solved':>6} | {'Avg time (s)':>12}")
print("-" * 42)

for pop in POP_SIZES:
    gens, solved, times = [], 0, []
    for seed in SEEDS:
        random.seed(seed)
        start = time.time()
        with redirect_stdout(io.StringIO()):  # hide the per-generation printing
            best, hist = ga.run_ga(pop_size=pop)
        times.append(time.time() - start)
        gens.append(len(hist))
        if ga.penalties(best)[0] == 0:
            solved += 1
    print(f"{pop:>5} | {sum(gens)/len(gens):>8.1f} | {solved:>3}/{len(SEEDS)} | {sum(times)/len(times):>12.2f}")