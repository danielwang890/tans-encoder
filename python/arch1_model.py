import math
import pandas as pd

class Encoder:
    def __init__(self, L, s_list, L_s, spread):
        """Initializes the encoder

        Args:
            L (int): the sum of frequencies, also the length of the table
            s_list (list): list of symbols in the message
            L_s (list): list of frequencies of the symbols
            spread (list): spread of the symbols
        """
        if L > 0 and (L & (L - 1)) != 0:
            raise ValueError("L must be a power of 2")
        
        self.L = L
        self.s_list = s_list
        self.L_s = L_s

        # setup the table        
        self.table = [0 for i in range(L)]
        
        # spread symbols using the spread function
        self.symbol_spread = spread
        
        # setup other variables
        self.k = None
        self.nb = None
        self.start = None
        
        # setup the encoder
        self.setup()
        
    def display_table(self):
        """Generates a pandas dataframe to display the encoding table

        Returns:
            pd.DataFrame: a pandas dataframe with the encoding table
        """
        table = []
        for i in range(self.L):
            table.append(self.table[i])
            
        df = pd.DataFrame({"Next": table,"State": [i for i in range(self.L, self.L*2)]})
        df.set_index("State", inplace=True)
        return df.T
    
    @staticmethod
    def use_bits(num, n_bits):
        """Uses the first n_bits LSB from num, and returns the bits and the remaining number after removing the bits.

        Args:
            num (int): the number to extract bits from
            n_bits (int): number of bits to extract

        Returns:
            (list, int): returns (bits_list, num) where bits_list is the list of bits extracted, and num is the remaining 
            number after removing the bits
        """
        # get the first n_bits (LSB) from num
        if n_bits == 0:
            return [], num
        bits = num & ((1 << n_bits) - 1)
        num >>= n_bits
        # convert bits to a list of 0s and 1s
        bits_list = [int(bit) for bit in bin(bits)[2:].zfill(n_bits)]
        return bits_list, num
     
    def setup(self):
        """Sets up the encoding table, calculates k, nb, start, and next values

        Returns:
            list: returns the encoding table list
        """
        
        # calculate R = log2(L), the number of bits needed to repent L
        R = int(math.log2(self.L))
        # calculate r = R + 1
        r = R + 1
        
        # define k, which is the number of bits needed to represent each symbol
        self.k = [R - math.floor(math.log2(self.L_s[i])) for i in range(len(self.L_s))]

        
        # define nb
        self.nb = [(self.k[i] << r) - (self.L_s[i] << self.k[i]) for i in range(len(self.L_s))]
        self.bound = [self.L_s[i] * (1 << self.k[i]) for i in range(len(self.L_s))]
        
        # define start
        self.start = [0 for i in range(len(self.L_s))]
        for i in range(len(self.L_s)):
            self.start[i] = -self.L_s[i] + sum([self.L_s[j] for j in range(i)])
        
        # define next
        next = self.L_s.copy()

        print("L:", self.L)
        print("s_list:", self.s_list)
        print("L_s:", self.L_s)
        print("k:", self.k)
        print("nb:", self.nb)
        print("start:", self.start)
        print("bound:", self.bound)
        
        # generate the encoding table
        for i in range(self.L):
            s = self.symbol_spread[i]
            self.table[self.start[s] + next[s]] = i + self.L
            next[s] += 1
            
        return self.table
    
    def encode_step(self, state, s):
        """A single step in the encoding process, encodes a single symbol

        Args:
            state (int): the current state of the encoding process, should be in the range [L,2L)
            s (void): the symbol to encode, can be of any type, but must be in the s_list

        Returns:
            (list, int): returns (bitstream, next state) where bitstream is the list of bits encoded, and next state is the next state
        """
        
        r = int(math.log2(self.L * 2))
                
        nbBits = (state + self.nb[s]) >> r
                
        bitstream, state = Encoder.use_bits(state, nbBits)

        index = self.start[s] + (state)
        state = self.table[index]

        
        return bitstream, state, index
    
    def encode(self, data, verbose=False):
        bitstream = []
        state = 0
        if len(data) > 0:
            _bits, state, index = self.encode_step(state, self.s_list.index(data[0]))
        state_orig = state  
        steps_info = []

        for s_sym in data:
            s_index = self.s_list.index(s_sym)
            old_state = state  
            current_bitstream = bitstream.copy()
            step_bits, new_state, index = self.encode_step(state, s_index)
            bitstream.extend(step_bits)
            if verbose:
                steps_info.append({
                    "symbol": s_sym,
                    "old_state": old_state,
                    "bitstream_before": current_bitstream,
                    "bits_out": step_bits,
                    "new_state": new_state,
                    "index": index,
                    "bitstream_after": bitstream.copy()
                })
            state = new_state  
        final_bits = Encoder.use_bits(state - self.L, int(math.log2(self.L)))[0]
        bitstream.extend(final_bits)
        orig_bits = Encoder.use_bits(state_orig - self.L, int(math.log2(self.L)))[0]
        bitstream.extend(orig_bits)
        if verbose:
            print("=== Encoding Steps ===")
            for i, info in enumerate(steps_info):
                print(f"Step {i}: symbol={info['symbol']}, "
                    f"old_state={info['old_state']}, "
                    # f"bitstream_before={info['bitstream_before']}, "

                    f"new_state={info['new_state']}, "
                    f"index={info['index']}, "
                    f"bits_out={info['bits_out']}, "
                    f"bitstream_after={info['bitstream_after']}")
            print("Final bits from (state - L):", final_bits)
            print("Bits from original state (state_orig - L):", orig_bits)
            print("=================================")
            # print("encodingTable =", res.table)
            # Write the output-bits log
            with open("goldenout.txt", "w") as f:
                for i, info in enumerate(steps_info):
                    bits_str = ''.join(str(b) for b in info['bits_out'])
                    bits_len = len(info['bits_out'])
                    f.write(f"{bits_str} {bits_len}\n")
                f.write(f"{''.join(str(b) for b in final_bits)} {len(final_bits)}\n")
                f.write(f"{''.join(str(b) for b in orig_bits)} {len(orig_bits)}\n")

            # Write goldenin.txt: the input symbols
            with open("goldenin.txt", "w") as f:
                for s in data:
                    f.write(f"{s}\n")
            return bitstream, state
    def export_mem(self, filename="encoding_table.mem"):
        """Exports the encoding table to a .mem file in hexadecimal format."""
        with open(filename, "w") as f:
            for val in self.table:
                f.write(f"{val:02X}\n")  # 2-digit hex, uppercase
    

    def export_encoding_table_sv(self, filename="encoding_table_case.txt", base_address=0x100):
        """Exports the encoding table as a SystemVerilog case block to a .txt file."""
        with open(filename, "w") as f:
            f.write("always_comb begin\n")
            f.write("    case (index)\n")
            for i, val in enumerate(self.table):
                hex_val = val  # add base_address here if needed
                f.write(f"        8'd{i:<3}: state_next = 12'h{hex_val:03X};\n")
            f.write("        default: state_next = 12'h000;\n")
            f.write("    endcase\n")
            f.write("end\n")

    
        
    
if __name__ == "__main__":

    s_list = [i for i in range(8)]
    # s_list = [i for i in range(16)]
    
    L_s = [50,40,60,50,30,24,1,1]
    # L_s = [7, 16, 2, 30, 15, 16, 3, 9, 34, 4, 17, 8, 1, 20, 17, 57]

    length = len(L_s)
    
    spread = [0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 5, 5, 5, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 4, 5, 5, 0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 5, 5, 0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 5, 5, 7, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 5, 5, 5, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 4, 5, 5, 0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 5, 5, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 5, 5, 6, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 4, 5, 5, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 5, 5, 0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 5, 5]
    
    # spread = [0, 1, 4, 3, 3, 5, 13, 8, 8, 10, 11, 14, 13, 15, 15, 15, 0, 1, 4, 3, 15, 5, 13, 8, 8, 10, 11, 14, 15, 15, 15, 15, 0, 1, 2, 3, 4, 5, 13, 8, 8, 10, 11, 14, 15, 15, 15, 15, 0, 1, 2, 3, 3, 5, 13, 8, 8, 10, 15, 14, 15, 15, 15, 15, 0, 1, 4, 3, 3, 5, 13, 8, 8, 10, 15, 14, 15, 15, 15, 15, 0, 1, 4, 3, 3, 5, 13, 8, 8, 10, 15, 14, 15, 15, 15, 15, 0, 1, 4, 3, 3, 5, 6, 8, 8, 10, 13, 14, 15, 15, 15, 15, 7, 1, 4, 3, 3, 5, 6, 8, 8, 10, 13, 14, 15, 15, 15, 15, 7, 1, 4, 3, 3, 5, 6, 8, 8, 8, 10, 13, 14, 15, 15, 15, 7, 1, 4, 3, 3, 5, 9, 8, 8, 8, 10, 13, 14, 15, 15, 15, 7, 1, 4, 3, 3, 5, 9, 8, 8, 10, 10, 13, 14, 15, 15, 15, 7, 1, 4, 3, 3, 5, 9, 8, 8, 10, 11, 13, 14, 15, 15, 15, 7, 1, 4, 3, 3, 5, 9, 8, 8, 10, 11, 12, 13, 14, 15, 15, 7, 1, 4, 3, 3, 5, 13, 8, 8, 10, 11, 15, 13, 14, 15, 15, 7, 1, 4, 3, 3, 5, 13, 8, 8, 10, 11, 14, 13, 14, 15, 15, 7, 1, 4, 3, 3, 5, 13, 8, 8, 10, 11, 14, 13, 15, 15, 15]
    res = Encoder(256, s_list, L_s, spread)
    
    # # calculate the time it takes, averaged over 10,000 runs
    # import time
    
    # n_iter = 100000
    
    # # warmup
    # for i in range(1000):
    #     res.encode([0,1,2,3,4])
    # start_time = time.time()
    # for i in range(10000):
    #     res.encode([0,1,2,3,4])
    # end_time = time.time()
    
    # print("Time taken in micro seconds: ", (end_time - start_time)*10**6/10000)
    
    print("Bitstream:",res.encode([0,1,2,3,4], verbose=True))

    res.export_encoding_table_sv("encoding_table_case.txt")
    # res.export_mem("encoding_table.mem") 