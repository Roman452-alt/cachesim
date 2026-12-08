import argparse
import csv
import inspect
import random
from pathlib import Path

 
from cachesim.arc import ARCCache
from cachesim.clock import ClockCache
from cachesim.lfu import LFUCache
from cachesim.lru import LRUCache
from cachesim.opt import OPTCache

POLICIES = {
    "lru": LRUCache,
    "clock": ClockCache,
    "lfu": LFUCache,
    "arc": ARCCache,
    "opt": OPTCache,
}


def generate_workloads(seed: int = 42) -> dict[str, list[int]]:
    """Генерирует набор трасс, имитирующих разные паттерны работы с памятью."""
    rng = random.Random(seed)

    # 1. Локальность обращений (правило 80/20: 80% запросов к 10 горячим страницам)
    locality = [
        rng.randint(1, 10) if rng.random() < 0.8 else rng.randint(11, 100)
        for _ in range(2000)
    ]

    # 2. Вымывание кэша (горячий набор -> одноразовое чтение большого файла -> возврат)
    hot_block = [rng.randint(1, 8) for _ in range(300)]
    sequential_scan = list(range(100, 350))
    scan_pollution = hot_block + sequential_scan + hot_block

    # 3. Циклический обход (кольцевой буфер на 20 страниц)
    cyclic_loop = list(range(1, 21)) * 50

    # 4. Чистое последовательное чтение без повторов
    pure_sequential = list(range(1, 501))

    return {
        "locality_80_20": locality,
        "scan_pollution": scan_pollution,
        "cyclic_loop": cyclic_loop,
        "pure_sequential": pure_sequential,
    }


def build_cache(policy_cls, capacity: int, trace: list[int]):
    """Создаёт экземпляр политики (учитывает, что OPT требует полную трассу заранее)."""
    params = inspect.signature(policy_cls.__init__).parameters
    if len(params) >= 3:
        cache = policy_cls(capacity, trace)
    else:
        cache = policy_cls(capacity)
        if hasattr(cache, "set_trace"):
            cache.set_trace(trace)
    return cache


def run_experiments(capacities: list[int], output_csv: Path, seed: int) -> None:
    workloads = generate_workloads(seed=seed)
    rows: list[dict[str, object]] = []

    header = f"{'Нагрузка':<18} | {'Кэш':<4} | {'Алгоритм':<8} | {'Hits':<6} | {'Misses':<6} | {'Hit Ratio':<9}"
    print(header)
    print("-" * len(header))

    for workload_name, trace in workloads.items():
        for capacity in capacities:
            for policy_name, policy_cls in POLICIES.items():
                cache = build_cache(policy_cls, capacity, trace)
                for page in trace:
                    cache.access(page)

                hits = getattr(cache, "hits", 0)
                misses = getattr(cache, "misses", len(trace) - hits)
                total = hits + misses
                hit_ratio = (hits / total * 100.0) if total else 0.0

                rows.append(
                    {
                        "workload": workload_name,
                        "capacity": capacity,
                        "algorithm": policy_name.upper(),
                        "requests": total,
                        "hits": hits,
                        "misses": misses,
                        "hit_ratio_pct": round(hit_ratio, 2),
                    }
                )
                print(
                    f"{workload_name:<18} | {capacity:<4} | {policy_name.upper():<8} | "
                    f"{hits:<6} | {misses:<6} | {hit_ratio:>7.2f}%"
                )
        print("-" * len(header))

    with output_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "workload",
                "capacity",
                "algorithm",
                "requests",
                "hits",
                "misses",
                "hit_ratio_pct",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nРезультаты сохранены в файл: {output_csv.resolve()}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Сравнительный прогон алгоритмов замещения страниц кэша"
    )
    parser.add_argument(
        "--capacities",
        type=int,
        nargs="+",
        default=[8, 16, 32],
        help="Размеры кэша в страницах (по умолчанию: 8 16 32)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("results.csv"),
        help="Путь для сохранения таблицы результатов в CSV",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Seed генератора случайных трасс",
    )
    args = parser.parse_args()
    run_experiments(
        capacities=args.capacities,
        output_csv=args.output,
        seed=args.seed,
    )


if __name__ == "__main__":
    main()