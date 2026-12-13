import sys
import time

n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
t0 = time.perf_counter()
a = []
b = []
for i in range(n):
    ra = []
    rb = []
    for j in range(n):
        ra.append((i + j) % 13)
        rb.append((i * j) % 11)
    a.append(ra)
    b.append(rb)
c = []
for i in range(n):
    row = []
    for j in range(n):
        acc = 0
        for k in range(n):
            acc = acc + a[i][k] * b[k][j]
        row.append(acc)
    c.append(row)
diag = 0
for i in range(n):
    diag = diag + c[i][i]
t1 = time.perf_counter()
print(f"CHECKSUM={diag}")
print(f"TIME_MS={(t1 - t0) * 1000:.3f}")
