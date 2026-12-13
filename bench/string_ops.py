import sys
import time

rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
t0 = time.perf_counter()
text = ""
i = 0
while i < rounds:
    text = text + "jzy"
    text = text + str(i % 10)
    i = i + 1
parts = text.split("j")
joined = "-".join(parts)
replaced = joined.replace("-", "")
pos = replaced.find("z9")
t1 = time.perf_counter()
print(f"CHECKSUM={len(text) + len(parts) + len(replaced) + pos}")
print(f"TIME_MS={(t1 - t0) * 1000:.3f}")
