import os
import resource
import time

TEST_FILE = "pagecache_test.bin"
FILE_SIZE_MB = 512
CHUNK_SIZE = 4096


def get_cached_kb() -> int:
    with open("/proc/meminfo", "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("Cached:"):
                return int(line.split()[1])
    return 0


def drop_caches() -> bool:
    os.system("sync")
    try:
        with open("/proc/sys/vm/drop_caches", "w", encoding="utf-8") as f:
            f.write("3\n")
        return True
    except PermissionError:
        return False


def read_file_benchmark(label: str) -> None:
    cached_before = get_cached_kb()
    res_before = resource.getrusage(resource.RUSAGE_SELF)
    t0 = time.perf_counter()

    total_bytes = 0
    with open(TEST_FILE, "rb") as f:
        while chunk := f.read(CHUNK_SIZE):
            total_bytes += len(chunk)

    elapsed = time.perf_counter() - t0
    res_after = resource.getrusage(resource.RUSAGE_SELF)
    cached_after = get_cached_kb()

    majflt = res_after.ru_majflt - res_before.ru_majflt
    minflt = res_after.ru_minflt - res_before.ru_minflt
    speed_mb_s = (total_bytes / (1024 * 1024)) / elapsed
    cached_diff_mb = (cached_after - cached_before) / 1024

    print(f"[{label}]")
    print(f"  Время чтения:       {elapsed:.4f} с ({speed_mb_s:.1f} МБ/с)")
    print(f"  Major page faults:  {majflt} (обращения к диску)")
    print(f"  Minor page faults:  {minflt} (страницы из RAM)")
    print(f"  Дельта Page Cache:  {cached_diff_mb:+.1f} МБ\n")


def main() -> None:
    print(f"Создание тестового файла {FILE_SIZE_MB} МБ на диске...")
    with open(TEST_FILE, "wb") as f:
        for _ in range(FILE_SIZE_MB):
            f.write(os.urandom(1024 * 1024))
        f.flush()
        os.fsync(f.fileno())

    try:
        if not drop_caches():
            print("Внимание: запустите через sudo, иначе сброс page cache не сработает!\n")

        read_file_benchmark("Холодное чтение (после сброса кэша)")
        read_file_benchmark("Горячее чтение (из page cache ядра)")
    finally:
        if os.path.exists(TEST_FILE):
            os.remove(TEST_FILE)


if __name__ == "__main__":
    main()
