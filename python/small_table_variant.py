import itertools
import math
#1st: enter the number of type of symbols and probability distribution manually (F{}) 
#2nd: get U from user.
#=> output the encoding table.

# Step 1: Get the values of a and b from the user
A = int(input("How many kinds of symbols('A'): "))
U = int(input("Enter the number 'U': "))

def is_power_of_two(n):
    return n > 0 and (n & (n - 1)) == 0
if not is_power_of_two(U):
    print("Error: 'U' must be a power of 2.")
    exit()

# Step 2: Prompt user to enter 'a' numbers, space-separated
input_str = input(f"Enter {A} numbers separated by spaces: ")

# Step 3: Split the input string and convert each to an integer
numbers = list(map(int, input_str.strip().split()))

# Step 4: Check if the correct number of inputs were given
if len(numbers) != A:
    print(f"Error: You entered {len(numbers)} numbers instead of {A}.")
else:
    print("Stored array:", numbers)
    
### Result: array (numbers) stored ###

#CDF
CDF = [0]  # Start with 0
for num in numbers:
    CDF.append(CDF[-1] + num)
#CDFprime
total = CDF[-1]
CDFprime = [math.floor((value * U) / total) for value in CDF]
#NUMprime
NUMprime = [CDFprime[i+1] - CDFprime[i] for i in range(len(CDFprime)-1)]

for i in range(len(NUMprime)):
    if numbers[i] != 0 and NUMprime[i] == 0:
        # Find index of the smallest element > 1 in NUMprime
        candidates = [(val, idx) for idx, val in enumerate(NUMprime) if val > 1]
        if not candidates:
            raise ValueError("No element greater than 1 to steal from!")
        min_val, min_idx = min(candidates, key=lambda x: x[0])
        
        # Steal one from that element
        NUMprime[min_idx] -= 1
        NUMprime[i] += 1

print("Numbers:", numbers)
print("CDF:", CDF)
print("CDFprime:", CDFprime)
print("NUMprime:", NUMprime)

Labc = []
for val in NUMprime:
    if val <= 1:
        Labc.append(1)
    else:
        Labc.append(2 ** ((val).bit_length() - 1))
print("Labc:", Labc)

Ltotal = sum(Labc)
rank = [NUMprime[i] / Labc[i] for i in range(len(NUMprime))]
num_upper = [NUMprime[i] - Labc[i] for i in range(len(NUMprime))]
num_lower = [2 * Labc[i] - NUMprime[i] for i in range(len(NUMprime))]

print("Ltotal:", Ltotal)
print("rank:", rank)
print("num_upper:", num_upper)
print("num_lower:", num_lower)

Iabc = []
for val in Labc:
    row = list(range(val, 2 * val))
    Iabc.append(row)

print("Iabc:")
for row in Iabc:
    print(row)

### Result: finish preparing all the elements required for building encoding table ###

# Determine next state range:
next_state_start = Ltotal
next_state_end = 2 * Ltotal - 1
next_state_count = next_state_end - next_state_start + 1

# Calculate how to split into upper and lower parts by bits:
num_bits = (next_state_end).bit_length()
# Number of next states in upper part:
upper_count = 2 ** (num_bits - 1) - Ltotal  # number of states in upper part
lower_count = next_state_count - upper_count

# Upper and lower next state ranges:
upper_next_states = list(range(next_state_start, next_state_start + upper_count))
lower_next_states = list(range(next_state_start + upper_count, next_state_end + 1))

# Sort symbols by rank descending (symbol = index)
symbols_sorted = sorted(range(len(rank)), key=lambda x: rank[x], reverse=True)

# Prepare EncodingTable: list of rows [next_state, symbol, current_state]
EncodingTable = []

# Pointers to next free index in upper and lower parts
upper_idx = 0
lower_idx = 0

for sym in symbols_sorted:
    # Get number to fill in upper and lower for this symbol
    up_num = num_upper[sym]
    low_num = num_lower[sym]
    
    # Current state list for this symbol is Iabc[sym]
    current_states = Iabc[sym]
    
    # Fill upper part
    for i in range(up_num):
        if upper_idx >= len(upper_next_states):
            raise ValueError("Upper next states overflow")
        next_state = upper_next_states[upper_idx]
        current_state = current_states[i]
        EncodingTable.append([next_state, sym, current_state])
        upper_idx += 1
    
    # Fill lower part
    for i in range(low_num):
        if lower_idx >= len(lower_next_states):
            raise ValueError("Lower next states overflow")
        next_state = lower_next_states[lower_idx]
        current_state = current_states[up_num + i]
        EncodingTable.append([next_state, sym, current_state])
        lower_idx += 1
        
EncodingTable.sort(key=lambda x: x[0])

# Output
print("Labc:", Labc)
print("Ltotal:", Ltotal)
print("Iabc:", Iabc)
print("Rank (descending):", [(sym, rank[sym]) for sym in symbols_sorted])
print("Upper next states:", upper_next_states)
print("Lower next states:", lower_next_states)
print("\nEncoding Table rows (next_state, symbol, current_state):")
for row in EncodingTable:
    print(row)