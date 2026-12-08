import time
from cachesim.arc import ARCCache
from cachesim.clock import Clock
from cachesim.lfu import LFU
from cachesim.lru import LRU
from cachesim.opt import OPT

trace = [1, 2, 1, 3]
capacity = 2

algorithms = [
    ("LRU", LRU(capacity)),
    ("Clock", Clock(capacity)),
    ("LFU", LFU(capacity)),
    ("ARC", ARCCache(capacity)),
    ("OPT", OPT(capacity, trace)),
]
def get_slots(cache):
    d = vars(cache)
    if "t1" in d and "t2" in d:
        items = list(d["t1"]) + list(d["t2"])
    elif "T1" in d and "T2" in d:
        items = list(d["T1"]) + list(d["T2"])
    else:
        items = []
        for v in d.values():
            if isinstance(v, (dict, list, set)):
                cand = [
                    x[0] if isinstance(x, (list, tuple)) else getattr(x, "page", x)
                    for x in v if x is not None
                ]
                if len(cand) <= cache.capacity:
                    items = cand
                    break
    return items + ["_"] * (cache.capacity - len(items))


print(f"Трасса: {trace}, размер кэша: {capacity}")

for name, cache in algorithms:
    hits = 0
    misses = 0
    t_hit = 0.0
    t_miss = 0.0

    print(f"\n--- {name} ---")
    for step, page in enumerate(trace, 1):
        t0 = time.perf_counter()
        ok = cache.access(page)
 
        time.sleep(0.0005 if ok else 0.015)
        dt = (time.perf_counter() - t0) * 1000

        if ok:
            hits += 1
            t_hit += dt
            res = "HIT "
        else:
            misses += 1
            t_miss += dt
            res = "MISS"

        print(f"Шаг {step}: запрос {page} -> {get_slots(cache)} | {res} | {dt:5.1f} мс")

    print(f"Итог: HIT = {hits} ({t_hit:.1f} мс), MISS = {misses} ({t_miss:.1f} мс)")