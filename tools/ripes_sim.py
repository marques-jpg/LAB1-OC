#!/usr/bin/env python3
"""Model of the Ripes data cache running e3/workload.asm (Exercise 3).

Replays the exact data-memory accesses of workload.asm (256 stores in loop1,
128 loads + 128 stores in loop2) through a configurable cache and reports
hits, misses, writebacks and hit rate, mirroring the statistics Ripes shows.

It is a planning aid: use it to choose which configurations to try, then take
the numbers for the report from Ripes itself.

Examples:
    python3 tools/ripes_sim.py --sets 16 --ways 2 --words 8
    python3 tools/ripes_sim.py --sweep            # every S,A,W within 1 KiB
    python3 tools/ripes_sim.py --sweep --full     # only configs using all 1 KiB
    python3 tools/ripes_sim.py --presets          # the 3 built-in Ripes presets
"""
import argparse
import itertools
import signal

N = 64          # MAGICNUMBER
N2 = 3          # MAGICNUMBER2
A_OFF, B_OFF, C_OFF, D_OFF = 0, 256, 512, 768
DATA_BASE = 0x10000000   # Ripes default .data start; buffer is its first symbol
BUDGET_BITS = 8192
# Built-in presets of Ripes v2.2.6 (src/ripessettings.cpp): all write-back,
# write-allocate, LRU. (name, S, A, W)
PRESETS = [
    ("32-entry 4-word direct-mapped", 32, 1, 4),
    ("32-entry 4-word fully associative", 1, 32, 4),
    ("32-entry 4-word 2-way set associative", 16, 2, 4),
]


def workload_trace(base=DATA_BASE):
    """(is_write, byte_address) in program order, as executed by workload.asm."""
    trace = []
    for i in range(N):                       # loop1: a, b, c, d stores
        trace.append((True, base + A_OFF + 4 * i))
        trace.append((True, base + B_OFF + 4 * i))
        trace.append((True, base + C_OFF + 4 * i))
        trace.append((True, base + D_OFF + 4 * N2 * i))
    for i in range(N):                       # loop2: lw b, lw d, sw a, sw c
        trace.append((False, base + B_OFF + 4 * i))
        trace.append((False, base + D_OFF + 4 * N2 * i))
        trace.append((True, base + A_OFF + 4 * i))
        trace.append((True, base + C_OFF + 4 * i))
    return trace


def simulate(sets, ways, words, write_back=True, write_allocate=True, lru=True,
             base=DATA_BASE, seed=0):
    """Return dict with hits, misses, writebacks for one cache configuration.

    Policies follow Ripes v2.2.6 (src/cachesim/cachesim.cpp): an invalid way is
    filled first, then true LRU picks the victim; a write miss without
    write-allocate does not install the line. An access counts as one writeback
    if it evicts a dirty line, is a write under write-through, or is a write
    miss without write-allocate. Ripes' random replacement (std::rand, may also
    pick an invalid way) is not reproducible, so --random is only indicative.
    """
    import random
    rng = random.Random(seed)
    line_bytes = 4 * words
    # each set: list of [tag, dirty], index 0 = most recently used
    cache = [[] for _ in range(sets)]
    hits = misses = writebacks = 0
    for is_write, addr in workload_trace(base):
        block = addr // line_bytes
        index, tag = block % sets, block // sets
        lines = cache[index]
        pos = next((k for k, ln in enumerate(lines) if ln[0] == tag), None)
        writeback = False
        if pos is not None:
            hits += 1
            line = lines.pop(pos) if lru else lines[pos]
            if lru:
                lines.insert(0, line)
        else:
            misses += 1
            if is_write and not write_allocate:
                line = None
                writeback = True
            else:
                if len(lines) == ways:
                    victim = lines.pop() if lru else lines.pop(rng.randrange(ways))
                    writeback = victim[1]
                line = [tag, False]
                lines.insert(0, line)
        if is_write:
            if not write_back:
                writeback = True
            elif line is not None:
                line[1] = True
        writebacks += writeback
    total = hits + misses
    return {
        "S": sets, "A": ways, "W": words,
        "bytes": sets * ways * words * 4,
        "hits": hits, "misses": misses, "writebacks": writebacks,
        "hit_rate": 100.0 * hits / total,
    }


def fmt_row(r):
    return (f"| {r['S']:>4} | {r['A']:>3} | {r['W']:>3} | {r['bytes']:>5} B "
            f"| {r['hits']:>4} | {r['misses']:>4} | {r['writebacks']:>4} "
            f"| {r['hit_rate']:6.2f} % |")


HEADER = ("|    S |   A |   W |  Data C |  Hits | Miss |  WB | Hit rate |\n"
          "| ---: | --: | --: | ------: | ---: | ---: | --: | -------: |")


def main():
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # quiet when piped to head
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sets", type=int, help="S, number of sets")
    p.add_argument("--ways", type=int, help="A, ways per set")
    p.add_argument("--words", type=int, help="W, 4-byte words per line")
    p.add_argument("--write-through", action="store_true")
    p.add_argument("--no-write-allocate", action="store_true")
    p.add_argument("--random", action="store_true", help="random replacement instead of LRU")
    p.add_argument("--base", type=lambda s: int(s, 0), default=DATA_BASE,
                   help="address of buffer (default 0x10000000)")
    p.add_argument("--sweep", action="store_true",
                   help="all power-of-two S,A,W with S*A*W*32 <= 8192 bits (WB, WA, LRU)")
    p.add_argument("--full", action="store_true", help="with --sweep: only S*A*W*32 == 8192")
    p.add_argument("--presets", action="store_true", help="the built-in Ripes presets")
    args = p.parse_args()

    if args.presets:
        print(HEADER)
        for name, s, a, w in PRESETS:
            print(fmt_row(simulate(s, a, w, base=args.base)), name)
        return

    if args.sweep:
        pows = [2 ** k for k in range(9)]
        rows = []
        for s, a, w in itertools.product(pows, pows, pows):
            bits = s * a * w * 32
            if bits > BUDGET_BITS or (args.full and bits != BUDGET_BITS):
                continue
            rows.append(simulate(s, a, w, base=args.base))
        rows.sort(key=lambda r: (r["misses"], r["writebacks"], -r["bytes"], r["A"]))
        print(HEADER)
        for r in rows:
            print(fmt_row(r))
        return

    if None in (args.sets, args.ways, args.words):
        p.error("give --sets, --ways and --words, or use --sweep")
    r = simulate(args.sets, args.ways, args.words,
                 write_back=not args.write_through,
                 write_allocate=not args.no_write_allocate,
                 lru=not args.random, base=args.base)
    print(HEADER)
    print(fmt_row(r))


if __name__ == "__main__":
    main()
