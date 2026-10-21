# E3 plan: cache design with Ripes

This plan covers handout §4.3 (a), (b) and (c), from setup to the text in the response doc.

The predicted numbers come from `tools/ripes_sim.py`, which replays the 512 data
accesses of `workload.asm` with the cache logic of Ripes v2.2.6
(`src/cachesim/cachesim.cpp`). The presets and the default data address were also
checked against the Ripes source. Use the predictions to know what to expect, but
**the report must quote the numbers Ripes shows**. If a number differs, see
[Troubleshooting](#troubleshooting).

---

## 0. What the workload does

| Array | Offset from `buffer` | Bytes touched | Access step | Loop 1 | Loop 2 |
|---|---:|---:|---:|---|---|
| `a` | 0 | 256 | 4 B | store | store |
| `b` | 256 | 256 | 4 B | store | load |
| `c` | 512 | 256 | 4 B | store | store |
| `d` | 768 | 768 span, 256 used | 12 B | store | load |

- **512 data accesses in total**: loop 1 has 64 × 4 stores. Loop 2 has 64 × (2 loads + 2 stores).
  Use **hits + misses = 512** to check every Ripes run.
- Per iteration, loop 1 touches a, b, c, d and loop 2 touches b, d, a, c. So **four
  streams are live at once**.
- All four arrays start at multiples of 256 B. In any cache where (sets × line size)
  divides 256 B, `a[i]`, `b[i]` and `c[i]` land in the **same set**. That is where
  the conflict misses come from.
- `d` uses one word in three, so long lines carry some unused data for it.
- `buffer` is the first symbol in `.data`, so it sits at **0x10000000**, the Ripes
  default data start.

## 1. Setup (once)

1. Open Ripes (on Windows, unzip `archived/Ripes-v2.2.6-win-x86_64.zip`). Write down the version from
   Help → About (expected **2.2.6**).
2. Processor selection (chip icon): **RISC-V → 32-bit → Single-cycle processor**.
3. Editor tab: File → Load Program → Source File → `e3/workload.asm`. Check that it
   assembles with no errors. Never edit the code.
4. Cache tab: work only in the **Data cache** panel. Leave the instruction cache
   at its defaults.
5. Check the address once: step a few instructions and confirm `x12` = `0x10000000`
   after the `la`. If it differs, see [Troubleshooting](#troubleshooting).

**Field mapping in Ripes** (each field is an exponent N; the value is 2^N, up to 2^10):

| Ripes field | Handout symbol | Example: S=16, A=2, W=4 |
|---|---|---|
| 2^N Lines | S (sets) | 4 |
| 2^N Ways | A | 1 |
| 2^N Words/Line | W | 2 |
| Wr. hit | write-hit policy | Write-back |
| Wr. miss | write-miss policy | Write allocate |
| Repl. policy | replacement | LRU |

Capacity is C = S·A·W·4 bytes, and the budget is S·A·W ≤ 256 (8192 bits / 32).

## 2. Procedure for every configuration

1. Set the fields, or pick the preset.
2. **Reset** the simulation (⟲), so the cache is empty and the counters are zero.
3. **Run** the whole program once (▶▶) until it reaches the `ecall` exit. Don't do a warm-up run.
4. Record Hits, Misses, Writebacks and the hit rate from the cache panel.
5. Check: hits + misses = 512. If not, the run was incomplete or not reset.
6. Fill in the spreadsheet or table right away: config → numbers.

## 3. Question (a): the three built-in presets

These are the only three presets in Ripes 2.2.6. All use write-back, write-allocate
and LRU. Take the policies from the Ripes UI after selecting each preset, because
they are part of the answer.

| Preset name | S | A | W | C | Predicted hits | Misses | WB | Hit rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 32-entry 4-word direct-mapped | 32 | 1 | 4 | 512 B | 120 | 392 | 315 | 23.44 % |
| 32-entry 4-word fully associative | 1 | 32 | 4 | 512 B | 320 | 192 | 116 | 62.50 % |
| 32-entry 4-word 2-way set associative | 16 | 2 | 4 | 512 B | 28 | 484 | 360 | 5.47 % |

Why the numbers look like this (useful for (c)):
- **2-way is the worst.** Sets × line = 16 × 16 B = 256 B, so `a[i]`, `b[i]` and
  `c[i]` share one set. Three streams take turns on 2 ways, and LRU always evicts the
  line needed next, so there is almost no reuse.
- **Direct-mapped**: sets × line = 512 B, so `a` and `c` collide (offsets 0 and 512),
  and `d` collides with `b` (and later with `a` and `c`).
- **Fully associative** has no conflicts. Each loop misses exactly once per 16 B line
  (96 lines × 2 loops = 192), because the 1536 B footprint is larger than 512 B.

## 4. Question (b): choosing a configuration (1 KiB, write-back, write-allocate, LRU)

Rules from the handout:
- [ ] at least 6 distinct configurations
- [ ] both direct-mapped and set-associative designs
- [ ] at least 3 line sizes
- [ ] power-of-two S, A, W with S·A·W·32 ≤ 8192
- [ ] full budget (1 KiB) when comparing associativity and line size
- [ ] write-back, write-allocate, LRU on all of them

Recommended test set. All use the full 1 KiB and cover 4 line sizes. Run them in this
order: the first block varies the line size, the second varies the associativity.

| # | S | A | W | Line | Type | C | Pred. hits | Misses | WB | Hit rate |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
| 1 | 64 | 1 | 4 | 16 B | direct-mapped | 1024 B | 346 | 166 | 76 | 67.58 % |
| 2 | 32 | 1 | 8 | 32 B | direct-mapped | 1024 B | 414 | 98 | 48 | 80.86 % |
| 3 | 16 | 1 | 16 | 64 B | direct-mapped | 1024 B | 418 | 94 | 54 | 81.64 % |
| 4 | 4 | 1 | 64 | 256 B | direct-mapped | 1024 B | 341 | 171 | 105 | 66.60 % |
| 5 | 8 | 2 | 16 | 64 B | 2-way | 1024 B | 407 | 105 | 73 | 79.49 % |
| 6 | 4 | 4 | 16 | 64 B | 4-way | 1024 B | 466 | 46 | 23 | 91.02 % |
| 7 | 2 | 4 | 32 | 128 B | 4-way | 1024 B | 490 | 22 | 11 | 95.70 % |
| 8 | 1 | 4 | 64 | 256 B | 4-way, 1 set (fully assoc.) | 1024 B | **501** | **11** | **5** | **97.85 %** |

Optional extras if you want more points for the discussion:
`S=16 A=4 W=4` (190 misses: 4 ways do not help with 16 B lines, which capacity limits),
`S=2 A=2 W=64` (133), `S=1 A=8 W=32` (24).

Run everything at once with `python3 tools/ripes_sim.py --sweep --full`, which lists
all full-budget configs, best first.

**Expected winner: #8, S=1, A=4, W=64** (4 lines of 256 B, one set). It is the best
of the whole design space, smaller caches included (`--sweep`), with 11 misses and no tie. The runner-up is #7 with 22. If
you'd rather the winner were not technically fully associative, #7 (2 sets × 4 ways)
is the best real set-associative design. Either way, the handout says to select the
one with the fewest misses among those tested.

**Screenshot:** set up #8, reset, run, then capture the whole cache tab with the
configuration fields (Lines/Ways/Words, policies) and the final Hits / Misses /
Writebacks / hit rate visible together. Save it as `e3/screenshot_best.png` and paste
it into the doc.

## 5. Question (c): justification (answer outline)

**Part 1: why #8 beats an alternative.** Compare it with #3 (DM, 64 B lines, 94
misses) and #1 (DM, 16 B, 166), and mention the 2-way preset.

- **Spatial locality.** `a`, `b` and `c` are walked 4 B at a time, so a 256 B line
  serves 64 consecutive accesses for one miss. `d` (12 B step) gets about 21 uses per
  line. Longer lines cut cold misses: with 16 B lines each loop needs 96 line fills.
  With 256 B lines it needs only 6 (a, b, c and three d lines).
- **Conflicts.** The arrays sit at multiples of 256 B, so in direct-mapped designs
  `a[i]`, `b[i]` and `c[i]` fight over the same frame and evict each other with dirty
  writebacks (#1: 166 misses, 76 WB). With 4 ways there is one way per live stream
  (a, b, c, d), so the four streams never evict each other inside an iteration.
- **Hand trace of #8.** Loop 1: 4 cold misses, plus 2 when `d` moves to its 2nd and
  3rd line = 6. Loop 2: the first iteration brings `d`'s first line back, which
  evicts `a`; then `a` and `c` are refetched (3 misses); then 2 more `d` line changes
  = 5. Total **11 misses, 5 writebacks**: 2 dirty `d` lines evicted during loop 1,
  then `a`, `c` and the last dirty `d` line evicted at the start of loop 2.
- **Capacity.** The footprint is 1536 B, larger than 1 KiB, but only 4 lines are live
  at any time, so 4 large lines are enough. Associativity alone doesn't fix this: with
  16 B lines, 4-way (`S=16 A=4 W=4`) still misses 190 times.
  Associativity and long lines are needed together.

**Part 2: would it be best for every program with the same total array size?** No.
- It is tuned to **4 sequential streams**. A program with 5 or more interleaved arrays
  would thrash 4 ways, just like the 2-way preset does here with 3 streams.
- With **irregular or large-stride access** (pointer chasing, a stride ≥ 256 B), each
  256 B fill brings in mostly unused data. Many small lines would do better.
- **Layout matters.** Moving the arrays by a non-multiple of 256 B changes which ones
  conflict, which changes the ranking of the direct-mapped and 2-way designs.
- Ripes only counts misses. On real hardware a 256 B line costs much more to transfer
  per miss, and a fully associative lookup is expensive. So "fewest misses" is not
  the same as "fastest".

## 6. Writing it up in the response doc

Add a **§4.3** section after 3.4, using the same style as the earlier answers:

1. **Setup line:** Ripes version, 32-bit single-cycle processor, data cache only,
   reset before every run, one full run.
2. **(a)** One table with preset name, S, A, W, C, write-hit / write-miss /
   replacement policy, hits, misses, writebacks, hit rate. Add two sentences on why
   2-way < direct-mapped < fully associative.
3. **(b)** The table from §4 with Ripes' numbers, then: "Selected configuration:
   S=1, A=4, W=64 (C = 1024 B), 11 misses; no tie." Then the screenshot.
4. **(c)** The two paragraphs from §5, with real numbers quoted from the table.

Report actual counts (S = 16), not exponents (2^4).

## 7. Final checklist

- [ ] Ripes version recorded
- [ ] (a) 3 presets: name, S, A, W, C, 3 policies, hits, misses, WB, hit rate
- [ ] (b) at least 6 configs at 1 KiB, write-back / write-allocate / LRU, direct-mapped
      and set-associative, at least 3 line sizes
- [ ] (b) every run checked with hits + misses = 512
- [ ] (b) winner stated, tie status stated
- [ ] (b) screenshot of the winner with its config and stats visible
- [ ] (c) comparison with at least one alternative (spatial locality, conflicts, capacity)
- [ ] (c) the "same total array size" question answered
- [ ] `e3/README.md` checklist ticked and the status in `CLAUDE.md` updated

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| hits + misses ≠ 512 | Not reset before running, or the run stopped early |
| Every number differs a little from the prediction | `buffer` isn't at 0x10000000: rerun the predictions with `python3 tools/ripes_sim.py --base 0x... --sets … --ways … --words …` |
| Only the writebacks differ | Wrong Wr. hit or Wr. miss policy, or the run was not reset |
| Different preset names or values | Custom presets saved in your Ripes settings: use the three named above |
| Random replacement gives different numbers each run | Expected (Ripes uses `std::rand`). Use LRU for (b) |
| Numbers differ from `e3/Lab1-E3-Ripes-Guide.html` | That guide's default trace uses the C order for loop 2 (b, a, d, c). `workload.asm` really does b, d, a, c, which `tools/ripes_sim.py` follows. The order changes some results, e.g. S=1 A=4 W=64 gives 10 misses with the C order and 11 with the asm. Paste `workload.asm` into the guide's simulator to make it match |
