import io
import random
import time
from contextlib import redirect_stdout

import ga_timetable as ga

RATES = [0.005, 0.01, 0.03, 0.06, 0.10]
SEEDS = [1, 2, 3, 4, 5]

print(f"{'Rate':>6} | {'Avg gens':>8} | {'Solved':>6} | {'Avg time (s)':>12}")
print("-" * 42)

for rate in RATES:
    ga.mutate.__defaults__ = (rate,)  # change the mutation rate used by the GA
    gens, solved, times = [], 0, []
    for seed in SEEDS:
        random.seed(seed)
        start = time.time()
        with redirect_stdout(io.StringIO()):
            best, hist = ga.run_ga(pop_size=50)
        times.append(time.time() - start)
        gens.append(len(hist))
        if ga.penalties(best)[0] == 0:
            solved += 1
    print(f"{rate:>6} | {sum(gens)/len(gens):>8.1f} | {solved:>3}/{len(SEEDS)} | {sum(times)/len(times):>12.2f}")