#!/usr/bin/env python3
"""collect_hard.py -- the composites left by factor_lists.py (lines n;?;c1,c2,...), one per line, smallest first,
for CADO-NFS (cado_job/hard_parts.txt).  Usage: python3 collect_hard.py OUT factor_output [factor_output ...]"""
import sys
cs = set()
for fn in sys.argv[2:]:
    for l in open(fn):
        g = l.rstrip("\n").split(";")
        if len(g) == 3 and g[1] == "?": cs |= set(g[2].split(","))
cs = sorted(cs, key=lambda c: (len(c), c))
open(sys.argv[1], "w").write("".join(c + "\n" for c in cs))
print(f"{len(cs)} composites, {len(cs[0]) if cs else 0}-{len(cs[-1]) if cs else 0} digits -> {sys.argv[1]}")
