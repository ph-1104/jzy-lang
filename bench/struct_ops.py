import sys
import time


class Particle:
    __slots__ = ("x", "y", "vx", "vy")

    def __init__(self, x, y, vx, vy):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy


n = int(sys.argv[1]) if len(sys.argv) > 1 else 50000
t0 = time.perf_counter()
items = []
i = 0
while i < n:
    items.append(Particle(i % 100, i % 71, 1, 2))
    i = i + 1
energy = 0
for p in items:
    p.x = p.x + p.vx
    p.y = p.y + p.vy
    energy = energy + p.x + p.y
t1 = time.perf_counter()
print(f"CHECKSUM={energy + len(items)}")
print(f"TIME_MS={(t1 - t0) * 1000:.3f}")
