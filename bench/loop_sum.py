import sys
import time

n = int(sys.argv[1]) if len(sys.argv) > 1 else 1000000
t0 = time.perf_counter()
i = 0
total = 0
while i < n:
    total = total + i % 7
    i = i + 1
t1 = time.perf_counter()
print(f"CHECKSUM={total}")
print(f"TIME_MS={(t1 - t0) * 1000:.3f}")
