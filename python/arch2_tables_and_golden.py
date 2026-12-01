import os
import random
import math
import pandas as pd

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "example_output")

# === Ls_generator functionality ===
# Parameters for Ls_generator
SYMBOL_COUNT = 8 
#L = 2 ** SYMBOL_COUNT
L = 16 * SYMBOL_COUNT
R = math.ceil(math.log2(SYMBOL_COUNT))
state_bits = math.ceil(math.log2((2*L-1)+1))
SEED1= 21
STEP = 3
output_file_path = os.path.join(OUT_DIR, "tANS_table.sv")

#---golden input/output---#
# Number of input patterns to generate
NUM = 500  # You can change this value as needed
SEED2 = 0
skew = 1.5

# Paths to output files
golden_in_path = os.path.join(OUT_DIR, "golden_in.txt")
golden_out_path = os.path.join(OUT_DIR, "golden_out.txt")
with_state_path = os.path.join(OUT_DIR, "with_state.txt")

random.seed(SEED1)
import random
# Step 1: Generate random proportions
raw_probs = [random.gammavariate(skew, 1) for _ in range(SYMBOL_COUNT)]

#calculate the shanon entropy
total = sum(raw_probs) 
probs = [p / total for p in raw_probs]
def shannon_entropy(probs):
    return -sum(p * math.log2(p) for p in probs if p > 0)
H = shannon_entropy(probs)

total = sum(raw_probs)
L_s = [round(p / total * L) for p in raw_probs]
# Step 2: Ensure each L_s[i] is at least 1
for i in range(SYMBOL_COUNT):
    if L_s[i] == 0:
        L_s[i] = 1

# Step 3: Fix total to be exactly L
delta = L - sum(L_s)

while delta != 0:
    for i in range(SYMBOL_COUNT):
        if delta == 0:
            break
        if delta > 0:
            L_s[i] += 1
            delta -= 1
        elif L_s[i] > 1:
            L_s[i] -= 1
            delta += 1
# Generate spread using a simple round-robin method
spread = [None] * L
step = STEP
positions = [i * step for i in range(SYMBOL_COUNT)]

for s in range(SYMBOL_COUNT):
    count = L_s[s]
    pos = positions[s]
    for _ in range(count):
        while spread[pos] is not None:
            pos = (pos + 1) % L
        spread[pos] = s
        pos = (pos + step) % L

# Ensure validity
assert len(spread) == L
assert all(s is not None for s in spread)

# Create DataFrame for L_s and print it
df = pd.DataFrame({'Symbol': list(range(SYMBOL_COUNT)), 'L_s': L_s})
ls_printable = "L_s = [" + ", ".join(str(v) for v in L_s) + "]"
spread_printable = "spread = [" + ", ".join(str(v) for v in spread) + "]"

print(ls_printable)
print(spread_printable)


# === state_table_generator functionality ===
symbols = list(range(len(L_s)))

# Calculate Start[s], K[s], Bound[s], Next[s]
Start = []
K = []
Bound = []
Next = L_s.copy()

for s in symbols:
    start_s = -L_s[s] + sum(L_s[:s])
    k_s = math.ceil(math.log2(L / L_s[s]))
    bound_s = L_s[s] * (1 << k_s)
    Start.append(start_s)
    K.append(k_s)
    Bound.append(bound_s)

# Build encodingTable
encodingTable = [0] * L
next_arr = L_s.copy()
start_arr = Start.copy()

for x in range(L, 2 * L):
    s = spread[x - L]
    encodingTable[start_arr[s] + (next_arr[s])] = x
    next_arr[s] += 1

# Build StateTable and NbBitsTable
state_table = {}
nbbits_table = {}

for s in symbols:
    for x in range(L, 2*L):
        c = 1 if x < Bound[s] else 0
        nbBits = K[s] - c
        addr = (x << R) | s
        index = Start[s] + (x >> nbBits) - L
        encoded_val = encodingTable[index]
        
        state_table[addr] = encoded_val
        nbbits_table[addr] = nbBits
        #print(f"Symbol: {s}, x: {x}, addr: {addr:06b} (x={x:04b}_s={s:02b}), state: {encoded_val}, nbBits: {nbBits}")

def to_sv_case_with_split_addr(mapping, var_name, var_def, first_val, x_bits=state_bits, s_bits=R):
    lines = []
    lines.append("always @(*) begin")
    lines.append(f"\t{var_name} = {var_def};")
    lines.append(f"\tif(state==IDLE) {var_name} = 'd{first_val};")
    lines.append("\telse if(is_findtable) begin")
    lines.append("\t\tcase(address)")
    for addr in sorted(mapping):
        x = addr >> s_bits
        s = addr & ((1 << s_bits) - 1)
        addr_bin = f"{x_bits+s_bits}'b{x:0{x_bits}b}_{s:0{s_bits}b}"
        val = mapping[addr]
        val_bits = max(1, val.bit_length())
        val_bin = f"{val_bits}'b{val:0{val_bits}b}"
        lines.append(f"\t\t\t{addr_bin}: {var_name} = {val_bin};")
    lines.append("\t\tendcase")
    lines.append("\tend")
    lines.append("end")
    return "\n".join(lines)

first_val_state = L
first_val_nbbits = 0

state_sv = to_sv_case_with_split_addr(state_table, "ans_state_nx", "ans_state", first_val_state)
nbbits_sv = to_sv_case_with_split_addr(nbbits_table, "nbBits_nx", "nbBits", first_val_nbbits)

# Print Verilog case blocks to terminal
# print("\n// StateTable case block:")
# print(state_sv)
# print("\n// NbBitsTable case block:")
# print(nbbits_sv)
# Python code to generate SystemVerilog case statement for masks based on SYMBOL_COUNT
def generate_sv_case_mask(symbol_count: int):
    bit_width = state_bits
    lines = []
    lines.append("always @(*) begin")
    lines.append("    case(nbBits)")
    for i in range(0, bit_width + 1):
        mask_value = (1 << i) - 1  # Generate mask with i LSBs set
        binary_str = f"{mask_value:0{bit_width}b}"  # binary string with leading zeros
        # Add underscore every 4 bits from the right for readability
        pretty_bin = "_".join(
            [binary_str[max(j - 4, 0):j] for j in range(len(binary_str), 0, -4)][::-1]
        )
        lines.append(f"        {i}: mask = {bit_width}'b{pretty_bin};")
    lines.append(f"        default: mask = 'd0;")
    lines.append("    endcase")
    lines.append("end")

    return "\n".join(lines)

# Example usage
mask_sv = generate_sv_case_mask(SYMBOL_COUNT)


# Combine and save output
output_sv = f"//1. MaskTable\n{mask_sv}\n\n//2. StateTable\n{state_sv}\n\n//3. nbBitsTable\n{nbbits_sv}\n"

print("Start array:       ", Start)
print("K array:           ", K)
print("Bound array:       ", Bound)
print("Encoding table:    ", encodingTable)

# Save to file (adjust the path if necessary)
try:
    with open(output_file_path, "w") as f:
        f.write(output_sv)
    print("file open and saved successfully")
except IOError as e:
    print(f"Error writing to file: {e}")
    
    
    
###################################################################################################################
###################################################################################################################
###################################################################################################################
# === Golden input/output generation ===
random.seed(SEED2)
# Step 1: Generate golden input
#golden_input = [random.randint(0, SYMBOL_COUNT - 1) for _ in range(NUM)]
#with open(golden_in_path, "w") as f:
#   for symbol in golden_input:
#       f.write(f"{symbol}\n")
        
def generate_symbol_sequence(L_s, NUM, seed=None):
    # Step 1: Calculate total and probability distribution
    probabilities = [count / NUM for count in L_s]
    
    # Step 2: Set the random seed if provided
    if seed is not None:
        random.seed(seed)
    
    # Step 3: Sample NUM symbols according to the distribution
    symbols = list(range(len(L_s)))
    sequence = random.choices(symbols, weights=probabilities, k=NUM)
    
    return sequence


golden_input = generate_symbol_sequence(L_s,NUM, SEED2)

def write_sequence_to_file(sequence, file_path):
    with open(file_path, 'w') as f:
        for symbol in sequence:
            f.write(f"{symbol}\n")
            
write_sequence_to_file(golden_input, golden_in_path)

# Step 2: Simulate to generate golden output
current_state = L
with open(golden_out_path, "w") as f:
    for symbol in golden_input:
        addr = (current_state << R) | symbol
        next_state = state_table[addr]
        nbBits = nbbits_table[addr]
        lsb = current_state & ((1 << nbBits) - 1)
        #f.write(f"{next_state} {bin(lsb)[2:].zfill(nbBits)} {nbBits}\n")
        f.write(f"{bin(lsb)[2:].zfill(nbBits)} {nbBits}\n")
        current_state = next_state
    f.write(f"{current_state}") #output only the next state
    
# Step 3: golden ouput with state
current_state = L
with open(with_state_path, "w") as f:
    for symbol in golden_input:
        addr = (current_state << R) | symbol
        next_state = state_table[addr]
        nbBits = nbbits_table[addr]
        
        #lsb = current_state & ((1 << nbBits) - 1)
        binary_str = bin(current_state)[2:]
        # Pad with leading zeros if needed
        binary_str = binary_str.zfill(nbBits)
        # Take the last `nbBits` bits
        lsb = binary_str[-nbBits:]
        
        f.write(f"symbol:{symbol} outbits:{lsb} nbBits:{nbBits} nextstate:{next_state}\n")
        #f.write(f"{bin(lsb)[2:].zfill(nbBits)} {nbBits}\n")
        current_state = next_state

#output for bits per symbol
def compute_avg_bits_per_symbol(L_s):
    avg_bits = 0.0
    for freq in L_s:
        if freq > 0:
            prob = freq / L
            avg_bits += prob * math.log2(L / freq)
    return avg_bits

avg_bits = compute_avg_bits_per_symbol(L_s)
print(f"Average bits per symbol: {avg_bits:.6f}")
print(f"Shannon entropy: {H:.6f} bits/symbol")



