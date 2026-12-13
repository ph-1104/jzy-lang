import sys
import time

n = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
t0 = time.perf_counter()
data = []
i = 0
while i < n:
    data.append((i * 37) % 1000)
    i = i + 1
total = 0
for v in data:
    total = total + v
head = []
for k in range(2000):
    head.append(data[n - 1 - k])
head.sort()
t1 = time.perf_counter()
print(f"CHECKSUM={total + head[0] + head[1999]}")
print(f"TIME_MS={(t1 - t0) * 1000:.3f}")
