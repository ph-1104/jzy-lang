import sys
import time


def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)


n = int(sys.argv[1]) if len(sys.argv) > 1 else 25
t0 = time.perf_counter()
result = fib(n)
t1 = time.perf_counter()
print(f"CHECKSUM={result}")
print(f"TIME_MS={(t1 - t0) * 1000:.3f}")
