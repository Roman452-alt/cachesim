import random
from cachesim.arc import ARCCache


def test_arc_promotion_and_ghost_adaptation() -> None:
    cache = ARCCache(capacity=2)
    assert cache.access(1) is False  # в T1
    assert cache.access(2) is False  # в T1
    assert cache.access(1) is True   # переход 1 из T1 в T2
    assert cache.access(3) is False  # вытесняет 2 из T1 в B1; T1=[3], T2=[1]

    # Повторное обращение к 2 (ghost hit в B1) должно увеличить параметр p
    assert cache.access(2) is False
    assert cache.p > 0.0
    assert 2 in cache.t2


def test_arc_invariants() -> None:
    rng = random.Random(42)
    capacity = 16
    cache = ARCCache(capacity=capacity)

    for _ in range(2000):
        cache.access(rng.randint(1, 80))
        assert len(cache.t1) + len(cache.t2) <= capacity
        assert len(cache.t1) + len(cache.b1) <= capacity
        assert (
            len(cache.t1) + len(cache.t2) + len(cache.b1) + len(cache.b2)
            <= 2 * capacity
        )


def test_arc_scan_resistance() -> None:
    # Горячий рабочий набор (страницы 1..4) + разовое сканирование (100..119) + возврат к горячему набору
    trace = ([1, 2, 3, 4] * 5) + list(range(100, 120)) + ([1, 2, 3, 4] * 5)
    arc = ARCCache(capacity=6)
    for page in trace:
        arc.access(page)

    # Горячие страницы остались в T2 и не были вымыты сканированием
    assert all(p in arc.t2 for p in (1, 2, 3, 4))