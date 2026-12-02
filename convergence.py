import io
import random
from contextlib import redirect_stdout

import matplotlib.pyplot as plt
import ga_timetable as ga

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5))

for pop in [20, 50, 200]:
    random.seed(1)
    with redirect_stdout(io.StringIO()):
        best, hist = ga.run_ga(pop_size=pop)
    gens = [g for g, h, s in hist]
    ax1.plot(gens, [h for g, h, s in hist], label=f"Population {pop}")
    ax2.plot(gens, [s for g, h, s in hist], label=f"Population {pop}")

ax1.set_title("Hard violations of best timetable")
ax1.set_xlabel("Generation")
ax1.set_ylabel("Hard violations")
ax2.set_title("Soft penalty of best timetable")
ax2.set_xlabel("Generation")
ax2.set_ylabel("Soft penalty")
for ax in (ax1, ax2):
    ax.legend()
    ax.grid(alpha=0.3)

plt.tight_layout()
plt.savefig("convergence.png", dpi=150)
print("Saved convergence.png")
plt.show()