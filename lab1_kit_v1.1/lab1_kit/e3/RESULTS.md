# E3 results (Ripes)

Measured in Ripes on the 32-bit single-cycle processor with `workload.asm`. Data cache
only; reset before each run; one full run. Every run has hits + misses = 512. All values
match `tools/ripes_sim.py`.

## (a) Built-in presets

| Preset | S | A | W | C | Write hit | Write miss | Repl. | Hits | Misses | Writebacks | Hit rate | Size (bits) |
|---|---:|---:|---:|---:|---|---|---|---:|---:|---:|---:|---:|
| 32-entry 4-word direct-mapped | 32 | 1 | 4 | 512 B | Write-back | Write allocate | LRU | 120 | 392 | 315 | 23.44 % | 4896 |
| 32-entry 4-word fully associative | 1 | 32 | 4 | 512 B | Write-back | Write allocate | LRU | 320 | 192 | 116 | 62.50 % | 5216 |
| 32-entry 4-word 2-way set associative | 16 | 2 | 4 | 512 B | Write-back | Write allocate | LRU | 28 | 484 | 360 | 5.47 % | 4960 |

## (b) 1 KiB configurations (write-back, write-allocate, LRU)

| # | Ripes Lines/Ways/Words | S | A | W | Line | Type | C | Hits | Misses | Writebacks | Hit rate | Size (bits) |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | 6/0/2 | 64 | 1 | 4 | 16 B | direct-mapped | 1024 B | 346 | 166 | 76 | 67.58 % | 9728 |
| 2 | 5/0/3 | 32 | 1 | 8 | 32 B | direct-mapped | 1024 B | 414 | 98 | 48 | 80.86 % | 8960 |
| 3 | 4/0/4 | 16 | 1 | 16 | 64 B | direct-mapped | 1024 B | 418 | 94 | 54 | 81.64 % | 8576 |
| 4 | 2/0/6 | 4 | 1 | 64 | 256 B | direct-mapped | 1024 B | 341 | 171 | 105 | 66.60 % | 8288 |
| 5 | 3/1/4 | 8 | 2 | 16 | 64 B | 2-way | 1024 B | 407 | 105 | 73 | 79.49 % | 8608 |
| 6 | 2/2/4 | 4 | 4 | 16 | 64 B | 4-way | 1024 B | 466 | 46 | 23 | 91.02 % | 8640 |
| 7 | 1/2/5 | 2 | 4 | 32 | 128 B | 4-way | 1024 B | 490 | 22 | 11 | 95.70 % | 8416 |
| 8 | 0/2/6 | 1 | 4 | 64 | 256 B | 4-way, 1 set (fully associative) | 1024 B | **501** | **11** | **5** | **97.85 %** | 8304 |

**Selected:** #8 (S=1, A=4, W=64), 11 misses, no tie. Best multi-set design: #7 (22 misses).

A first attempt at #7 used Lines = 2 (S=4, A=4, W=32, C = 2048 B, over budget):
500 / 12 / 0, Size 16816. It was discarded and rerun with Lines = 1.
