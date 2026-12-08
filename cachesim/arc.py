from collections import OrderedDict


class ARCCache:
    """Адаптивный алгоритм замещения страниц ARC (Megiddo & Modha, 2003)."""

    name = "ARC"

    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("Ёмкость кэша (capacity) должна быть положительным числом")
        self.capacity = capacity
        self.reset()

    def reset(self) -> None:
        # Рабочие списки страниц в кэше (суммарный размер <= capacity)
        self.t1: OrderedDict[int, None] = OrderedDict()  # Недавние (1 обращение)
        self.t2: OrderedDict[int, None] = OrderedDict()  # Частые (>= 2 обращений)

        # «Призрачные» списки (хранят только метаданные о недавно вытесненных страницах)
        self.b1: OrderedDict[int, None] = OrderedDict()  # Вытесненные из T1
        self.b2: OrderedDict[int, None] = OrderedDict()  # Вытесненные из T2

        # Адаптивный целевой размер списка T1 (0 <= p <= capacity)
        self.p: float = 0.0
        self.hits: int = 0
        self.misses: int = 0

    @property
    def hit_ratio(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total else 0.0

    def _replace(self, page: int) -> None:
        """Вытесняет одну страницу из T1 или T2 в соответствующий ghost-список."""
        if self.t1 and (
            len(self.t1) > self.p
            or (page in self.b2 and len(self.t1) == int(self.p))
        ):
            victim, _ = self.t1.popitem(last=False)
            self.b1[victim] = None
        else:
            victim, _ = self.t2.popitem(last=False)
            self.b2[victim] = None

    def access(self, page: int) -> bool:
        """Обрабатывает обращение к странице. Возвращает True при попадании (hit)."""
        # Случай 1: Попадание в кэш (страница в T1 или T2)
        if page in self.t1:
            self.hits += 1
            del self.t1[page]
            self.t2[page] = None  # Переводим из недавних в частые (MRU T2)
            return True

        if page in self.t2:
            self.hits += 1
            self.t2.move_to_end(page, last=True)
            return True

        # Далее — промах (cache miss)
        self.misses += 1

        # Случай 2: Попадание в призрачный список B1 -> увеличиваем квоту T1 (p)
        if page in self.b1:
            delta = (
                1.0
                if len(self.b1) >= len(self.b2)
                else len(self.b2) / len(self.b1)
            )
            self.p = min(float(self.capacity), self.p + delta)
            self._replace(page)
            del self.b1[page]
            self.t2[page] = None
            return False

        # Случай 3: Попадание в призрачный список B2 -> уменьшаем квоту T1 (p)
        if page in self.b2:
            delta = (
                1.0
                if len(self.b2) >= len(self.b1)
                else len(self.b1) / len(self.b2)
            )
            self.p = max(0.0, self.p - delta)
            self._replace(page)
            del self.b2[page]
            self.t2[page] = None
            return False

        # Случай 4: Полный промах (страницы нет ни в T1/T2, ни в B1/B2)
        l1_size = len(self.t1) + len(self.b1)
        if l1_size == self.capacity:
            if len(self.t1) < self.capacity:
                self.b1.popitem(last=False)
                self._replace(page)
            else:
                self.t1.popitem(last=False)
        else:
            total_tracked = (
                len(self.t1) + len(self.t2) + len(self.b1) + len(self.b2)
            )
            if total_tracked >= self.capacity:
                if total_tracked == 2 * self.capacity:
                    self.b2.popitem(last=False)
                self._replace(page)

        self.t1[page] = None
        return False