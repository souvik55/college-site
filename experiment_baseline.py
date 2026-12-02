import io
import random
from contextlib import redirect_stdout

import ga_timetable as ga

POP = 50
BUDGET = POP * 500          # 25,000 timetable evaluations for each method
SEEDS = [1, 2, 3, 4, 5]


def random_search(budget):
    best_h, best_s = 10**9, 10**9
    for n in range(1, budget + 1):
        h, s = ga.penalties(ga.random_chromosome())
        if (h, s) < (best_h, best_s):
            best_h, best_s = h, s
        if best_h == 0 and best_s <= 5:
            return best_h, best_s, n
    return best_h, best_s, budget


print(f"{'Method':<14} | {'Seed':>4} | {'Hard':>4} | {'Soft':>4} | {'Evaluations':>11}")
print("-" * 52)

ga_solved = rs_solved = 0
for seed in SEEDS:
    random.seed(seed)
    with redirect_stdout(io.StringIO()):
        best, hist = ga.run_ga(pop_size=POP, max_gen=500)
    h, s = ga.penalties(best)
    evals = len(hist) * POP
    ga_solved += (h == 0)
    print(f"{'Genetic Algo':<14} | {seed:>4} | {h:>4} | {s:>4} | {evals:>11}")

    random.seed(seed)
    h, s, n = random_search(BUDGET)
    rs_solved += (h == 0)
    print(f"{'Random search':<14} | {seed:>4} | {h:>4} | {s:>4} | {n:>11}")

print("-" * 52)
print(f"Solved (0 hard violations): GA {ga_solved}/{len(SEEDS)}, Random search {rs_solved}/{len(SEEDS)}")