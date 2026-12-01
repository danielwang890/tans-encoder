# tANS Entropy Encoder: Python Models and Table Generators

Python models, table generators and golden test data for a hardware tANS (tabled asymmetric numeral systems) entropy encoder. Our team used them to rebuild two published FPGA encoder architectures as ASIC designs in TSMC 40 nm.

Undergraduate research in the VLSI Signal Processing Lab, NYCU, Spring 2025. Advisor: Prof. Tian-Sheuan Chang. Team: Duan-Liang Wang (lead), Chih-Chi Li, Yu-Cheng Lee.

## Background

tANS (Duda, 2013) compresses close to the entropy limit, like arithmetic coding, but it encodes each symbol with a table lookup and a few bit operations, so it runs about as fast as Huffman coding. It's used in Zstandard, JPEG XL and AV1.

The encoder keeps a state x in [L, 2L). For each symbol s it shifts out a few low bits of x, then looks up the next state. Frequent symbols cost fewer bits.

Najmabadi et al. (2015) proposed two FPGA architectures for this loop. We implemented both as ASICs to see how they scale with the number of symbols.

## The two architectures

![Architecture 1 and Architecture 2](docs/architectures.svg)

- **Architecture 1** keeps three small per-symbol tables (k, start, bound) and computes the number of output bits and the next table index inside the loop: a compare, a subtract, a shift and an add before the table read.
- **Architecture 2** does all of that ahead of time. For every pair (x, s) it stores the next state and the bit count, so each step in the loop is a single table read at address {x, s}. The price is table size: L × S entries, and with L = 16·S that is 16·S², quadratic in the number of symbols.

## Results

![Clock rate vs. number of symbols](docs/throughput_vs_symbols.svg)

Both designs encode one symbol per cycle, so the clock rate is the throughput. Up to 32 symbols, Architecture 2 runs about twice as fast: 3.1 vs. 1.5 Gsymbols/s at 32 symbols, post-synthesis. At 64 symbols its table has grown enough that the advantage is gone (1.67 vs. 1.39 GHz). Architecture 1 degrades slowly, from 1.61 GHz at 8 symbols to 1.11 GHz at 512.

## What's in this repository

The encoder's state machine fits in a few lines; the tables are where the work is. Writing them by hand for every symbol count isn't practical. These scripts produce them:

| File | What it does |
|---|---|
| [`python/symbol_distribution.py`](python/symbol_distribution.py) | Draws a random symbol distribution, scales it to integer counts L_s that sum to L, and builds the spread (which states belong to which symbol) |
| [`python/arch1_model.py`](python/arch1_model.py) | Bit-accurate model of the Architecture 1 encoder: builds k, start, bound and the encoding table, encodes a message step by step, and writes golden input/output files and a SystemVerilog `case` block for the table |
| [`python/arch2_tables_and_golden.py`](python/arch2_tables_and_golden.py) | Generates the Architecture 2 StateTable and nbBitsTable as SystemVerilog, then encodes 500 random symbols to produce golden data for the testbench. It also prints the average bits per symbol next to the Shannon entropy, so the compression loss of a given table size and spread can be checked |
| [`python/small_table_variant.py`](python/small_table_variant.py) | Builds the encoding table for a published small-table variant of tANS, entered interactively |
| [`example_output/`](example_output) | One run of `arch2_tables_and_golden.py` with 8 symbols (L = 128): the generated `tANS_table.sv`, the input symbols, the expected output bits, and a trace with the state after every step |

Run with Python 3 and pandas, for example `python python/arch2_tables_and_golden.py`. Parameters (symbol count, seeds, skew, spread step) are at the top of each script.

The encoder RTL and the synthesis setup are not included.

## What came next

The table-size problem led to my next idea. Blanes et al. showed that the way symbols are spread across states changes the compression rate. I proposed moving that choice into hardware: swap pairs of states at run time and keep each swap that improves the rate. The semester ended before we could build it.

---

*The architectures are from Najmabadi, Wang, Baroud and Simon, "High Throughput Hardware Architectures for Asymmetric Numeral Systems Entropy Coding" (2015). The Python code is my own.*
