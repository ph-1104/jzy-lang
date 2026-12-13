import sys
import time

limit = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
t0 = time.perf_counter()
flags = []
for i in range(limit + 1):
    flags.append(True)
flags[0] = False
flags[1] = False
p = 2
while p * p <= limit:
    if flags[p]:
        j = p * p
        while j <= limit:
            flags[j] = False
            j = j + p
    p = p + 1
count = 0
for k in range(limit + 1):
    if flags[k]:
        count = count + 1
t1 = time.perf_counter()
print(f"CHECKSUM={count}")
print(f"TIME_MS={(t1 - t0) * 1000:.3f}")
