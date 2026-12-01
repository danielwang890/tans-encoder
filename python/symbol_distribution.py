import random

# Parameters
num_symbols = 16
L = 256

# Random probability distribution (Dirichlet, sums to 1), scaled to integer counts
raw_probs = [random.gammavariate(1, 1) for _ in range(num_symbols)]
total = sum(raw_probs)
L_s = [round(p / total * L) for p in raw_probs]

# Adjust L_s so it sums exactly to L (rounding error)
delta = L - sum(L_s)
while delta != 0:
    for i in range(num_symbols):
        if delta == 0:
            break
        if delta > 0:
            L_s[i] += 1
            delta -= 1
        elif L_s[i] > 1:
            L_s[i] -= 1
            delta += 1

# Build the spread (simple round-robin)
spread = [None] * L
step = L // num_symbols
positions = [i * step for i in range(num_symbols)]

for s in range(num_symbols):
    count = L_s[s]
    pos = positions[s]
    for _ in range(count):
        while spread[pos] is not None:
            pos = (pos + 1) % L
        spread[pos] = s
        pos = (pos + step) % L

# Sanity checks
assert len(spread) == L
assert all(s is not None for s in spread)

import pandas as pd
df = pd.DataFrame({'Symbol': list(range(num_symbols)), 'L_s': L_s})
# import ace_tools as tools; tools.display_dataframe_to_user(name="Symbol Frequency (L_s)", dataframe=df)
# Print L_s and spread in a copy-paste format

ls_printable = "L_s = [" + ", ".join(str(v) for v in L_s) + "]"
spread_printable = "spread = [" + ", ".join(str(v) for v in spread) + "]"

print(ls_printable)
print(spread_printable)
print(spread.__len__())



spread[:32]
