# E3: Cache design with Ripes

Handout §4. Use `workload.asm` unchanged for every run.

**Step-by-step plan with predicted results: [`PLAN.md`](PLAN.md).**

## Setup

1. Open Ripes (on Windows, unzip `archived/Ripes-v2.2.6-win-x86_64.zip`) and record
   the version.
2. Load `workload.asm` and select the **32-bit single-cycle** processor.
3. In the cache tab, configure the **data cache** only. Leave the instruction cache alone.
4. For each configuration, reset, run the whole program once (no warm-up), then
   record hits, misses and writebacks. Hit rate = hits / (hits + misses).

Ripes shows S (lines/sets), A (ways) and W (words per line) as 2^N; report the actual
counts. Data capacity is C = S·A·W·4 bytes.

## To do

- [ ] (a) 3 built-in presets: name, S, A, W, C, write-hit / write-miss / replacement
      policy, hits, misses, writebacks, hit rate
- [ ] (b) ≥ 6 configs with write-back, write-allocate and LRU, S·A·W·32 ≤ 8192 bits;
      direct-mapped and set-associative; ≥ 3 line sizes; full 1 KiB budget when
      comparing associativity and line size. Table of S, A, W, C, hits, misses,
      writebacks, hit rate. Pick the one with the fewest misses (say if there is a tie)
      and take a screenshot.
- [ ] (c) Explain why the winner beats one alternative (spatial locality, conflicts,
      capacity), and say whether it would be best for every program with the same
      total array size.

## Predicting results

`tools/ripes_sim.py` replays the workload's 512 data accesses and models the Ripes
policies. Use it to choose configurations, but put the numbers from Ripes in the report:

```bash
python3 tools/ripes_sim.py --sweep --full            # every full-budget config, best first
python3 tools/ripes_sim.py --sets 64 --ways 1 --words 4
```

It assumes `buffer` is at 0x10000000 (the Ripes `.data` default). Use `--base` if
Ripes shows a different address. `--presets` prints the three built-in presets.
