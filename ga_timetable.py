"""
GA-based academic timetable optimiser (prototype core for the College Management System).

Gene       : one class session -> (day, slot, room)
Chromosome : list of genes, one per session in SESSIONS
Fitness    : 1 / (1 + weighted penalties)
"""
import random
from collections import defaultdict

random.seed(7)

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]
SLOTS = 6  # periods per day

# ---------------- Input data (would come from the database) ----------------
ROOMS = {  # name: (capacity, type)
    "R101": (70, "class"), "R102": (70, "class"), "R103": (60, "class"),
    "R104": (60, "class"), "LAB1": (40, "lab"), "LAB2": (40, "lab"),
}
# section: strength
SECTIONS = {"CSE-A": 60, "CSE-B": 58, "ECE-A": 55}
# (section, subject, faculty, sessions_per_week, needs_lab)
COURSES = [
    ("CSE-A", "DSA", "F1", 4, False), ("CSE-A", "DBMS", "F2", 3, False),
    ("CSE-A", "OS", "F3", 3, False), ("CSE-A", "DSA-Lab", "F4", 2, True),
    ("CSE-A", "Maths", "F5", 3, False),
    ("CSE-B", "DSA", "F1", 4, False), ("CSE-B", "DBMS", "F2", 3, False),
    ("CSE-B", "OS", "F3", 3, False), ("CSE-B", "DBMS-Lab", "F4", 2, True),
    ("CSE-B", "Maths", "F5", 3, False),
    ("ECE-A", "Signals", "F6", 4, False), ("ECE-A", "Circuits", "F7", 3, False),
    ("ECE-A", "Maths", "F5", 3, False), ("ECE-A", "EC-Lab", "F8", 2, True),
    ("ECE-A", "EM", "F7", 3, False),
]
# faculty -> slots they cannot teach (day, slot)
UNAVAILABLE = {"F1": {("Wed", s) for s in range(SLOTS)}, "F6": {("Fri", 4), ("Fri", 5)}}
MAX_DAILY_LOAD = 4
# ---- Load the real data from the database (overrides the lists above) ----
import sqlite3
_conn = sqlite3.connect("college.db")
ROOMS = {n: (c, t) for n, c, t in _conn.execute("SELECT name, capacity, type FROM rooms")}
SECTIONS = dict(_conn.execute("SELECT name, strength FROM sections"))
COURSES = [(s, sub, f, n, bool(lab)) for s, sub, f, n, lab in _conn.execute(
    "SELECT section, subject, faculty_id, sessions_per_week, needs_lab FROM courses ORDER BY id")]
UNAVAILABLE = {}
for f, d, s in _conn.execute("SELECT faculty_id, day, slot FROM unavailability"):
    UNAVAILABLE.setdefault(f, set()).add((d, s))
_conn.close()

SESSIONS = []  # flat list of (section, subject, faculty, needs_lab)
for sec, sub, fac, n, lab in COURSES:
    SESSIONS += [(sec, sub, fac, lab)] * n

ROOM_NAMES = list(ROOMS)
HARD_W, SOFT_W = 1000, 5


def random_gene(needs_lab):
    pool = [r for r in ROOM_NAMES if (ROOMS[r][1] == "lab") == needs_lab]
    return (random.randrange(len(DAYS)), random.randrange(SLOTS), random.choice(pool))


def random_chromosome():
    return [random_gene(s[3]) for s in SESSIONS]


# ---------------- Fitness ----------------
def penalties(chrom):
    hard = soft = 0
    fac_at, sec_at, room_at = defaultdict(int), defaultdict(int), defaultdict(int)
    sec_day = defaultdict(list)   # (section, day) -> slots
    fac_day = defaultdict(int)
    sub_day = defaultdict(int)

    for (sec, sub, fac, lab), (d, s, r) in zip(SESSIONS, chrom):
        fac_at[(fac, d, s)] += 1
        sec_at[(sec, d, s)] += 1
        room_at[(r, d, s)] += 1
        sec_day[(sec, d)].append(s)
        fac_day[(fac, d)] += 1
        sub_day[(sec, sub, d)] += 1
        # hard: capacity, availability
        need = SECTIONS[sec] // 2 if lab else SECTIONS[sec]  # labs run in half-batches
        if ROOMS[r][0] < need:
            hard += 1
        if (DAYS[d], s) in UNAVAILABLE.get(fac, ()):
            hard += 1
    # hard: clashes
    for table in (fac_at, sec_at, room_at):
        hard += sum(c - 1 for c in table.values() if c > 1)
    # soft: idle gaps for students
    for slots in sec_day.values():
        slots.sort()
        soft += sum(b - a - 1 for a, b in zip(slots, slots[1:]))
    # soft: faculty overload, repeated subject in a day
    soft += sum(c - MAX_DAILY_LOAD for c in fac_day.values() if c > MAX_DAILY_LOAD)
    soft += sum(c - 1 for c in sub_day.values() if c > 1)
    return hard, soft


def fitness(chrom):
    h, s = penalties(chrom)
    return 1.0 / (1 + HARD_W * h + SOFT_W * s)


# ---------------- GA operators ----------------
def tournament(pop, fits, k=4):
    best = max(random.sample(range(len(pop)), k), key=lambda i: fits[i])
    return pop[best]


def crossover(a, b, rate=0.85):
    if random.random() > rate:
        return a[:]
    return [x if random.random() < 0.5 else y for x, y in zip(a, b)]  # uniform


def mutate(chrom, rate=0.03):
    for i, (sec, sub, fac, lab) in enumerate(SESSIONS):
        if random.random() < rate:
            d, s, r = chrom[i]
            choice = random.random()
            if choice < 0.4:
                s = random.randrange(SLOTS)
            elif choice < 0.7:
                d = random.randrange(len(DAYS))
            else:
                pool = [x for x in ROOM_NAMES if (ROOMS[x][1] == "lab") == lab]
                r = random.choice(pool)
            chrom[i] = (d, s, r)
    return chrom


def run_ga(pop_size=50, max_gen=500, elite_frac=0.04):
    pop = [random_chromosome() for _ in range(pop_size)]
    history = []
    n_elite = max(1, int(pop_size * elite_frac))
    for gen in range(max_gen):
        fits = [fitness(c) for c in pop]
        order = sorted(range(pop_size), key=lambda i: fits[i], reverse=True)
        best = pop[order[0]]
        h, s = penalties(best)
        history.append((gen, h, s))
        if gen % 25 == 0:
            print(f"gen {gen:4d} | hard={h:3d} soft={s:3d} fitness={fits[order[0]]:.5f}")
        if h == 0 and s <= 5:
            print(f"gen {gen:4d} | converged: hard={h} soft={s}")
            break
        nxt = [pop[i][:] for i in order[:n_elite]]  # elitism
        while len(nxt) < pop_size:
            nxt.append(mutate(crossover(tournament(pop, fits), tournament(pop, fits))))
        pop = nxt
    fits = [fitness(c) for c in pop]
    return pop[max(range(pop_size), key=lambda i: fits[i])], history


# ---------------- Output ----------------
def print_timetable(chrom):
    for sec in SECTIONS:
        print(f"\n=== {sec} ===")
        grid = [["-"] * SLOTS for _ in DAYS]
        for (s_sec, sub, fac, _), (d, s, r) in zip(SESSIONS, chrom):
            if s_sec == sec:
                grid[d][s] = f"{sub}/{fac}/{r}"
        print("      " + "".join(f"P{i+1:<18}" for i in range(SLOTS)))
        for d, row in zip(DAYS, grid):
            print(f"{d:<5} " + "".join(f"{c:<19}" for c in row))


if __name__ == "__main__":
    print(f"{len(SESSIONS)} sessions, {len(DAYS) * SLOTS} slots/week, {len(ROOMS)} rooms\n")
    best, hist = run_ga()
    h, s = penalties(best)
    print(f"\nFinal: hard violations = {h}, soft penalty = {s}")
    print_timetable(best)