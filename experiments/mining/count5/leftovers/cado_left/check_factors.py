#!/usr/bin/env python3
"""Check factors.txt from run.sh with PARI/GP: every product equals N, every factor is proved prime (isprime),
no TIMEOUT lines, and every number in the input list has a line.  Usage: python3 check_factors.py [hard_parts.txt] [factors.txt]
Fails (exit 1) on anything missing or wrong."""
import subprocess, sys
want = [l.strip() for l in open(sys.argv[1] if len(sys.argv) > 1 else "hard_parts.txt") if l.strip()]
got = {}
for l in open(sys.argv[2] if len(sys.argv) > 2 else "factors.txt"):
    if ":" in l:
        n, f = l.split(":", 1); got[n.strip()] = f.split()
bad = 0
for n in want:
    f = got.get(n)
    if not f or f == ["TIMEOUT"]:
        print(f"MISSING {n[:20]}... ({len(n)} digits)"); bad += 1; continue
    gp = f'v=[{",".join(f)}]; print(vecprod(v)=={n} && #select(x->!isprime(x),v)==0)'
    ok = subprocess.run(["gp", "-q", "-f"], input=gp, capture_output=True, text=True).stdout.strip()
    if ok != "1":
        print(f"WRONG   {n[:20]}... product or primality failed"); bad += 1
    else:
        print(f"OK      {len(n)} digits = {' * '.join(str(len(x)) + 'd' for x in f)}")
if bad:
    print(f"FAIL: {bad} of {len(want)}"); sys.exit(1)
print(f"PASS: all {len(want)} numbers fully factored into proved primes")
