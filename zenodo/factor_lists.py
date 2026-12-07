#!/usr/bin/env python3
"""factor_lists.py -- full prime factorisations of the listed numbers (certificates for the exact counts).

For each n;k;x:y,... line: a coprime basis (gcds) of n, every s = x + y, every t = n / s and the E = a^2 + ab + b^2 of
every line through three listed points splits n into pieces; known primes (--seed files: lines n;p^e*... or
Known primes (--seed files: lines n;p^e*..., CADO output N: p1 p2 ..., or JSON) are divided out first; PARI (gp)
factors what is left of each piece with a time limit; a piece that times out is tried again after the seeds. The product is checked against n. PARI's isprime proves every
prime it finds; seed primes are checked again by verify_counts.py.

Output: n;p1^e1*p2^e2*...   (n;?;c1,c2,... if a piece timed out: the composites still to factor)
Usage: python3 factor_lists.py LIST [LIST ...] --out factorisations.txt [--seed FILE ...] [--tlim 600] [--procs 8]
       [--skip earlier_output ...] [--maxdig D] [--gp gp]
"""
import argparse, json, re, subprocess, sys, time
from math import gcd
from multiprocessing import Pool
if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)

def lines_E(pts):
    """E of every line through three of the points (as signed pairs, both orders)."""
    P = set()
    for x, y in pts: P.add((x, y)); P.add((y, x))
    P = sorted(P); Es = set()
    for i in range(len(P)):
        for j in range(i + 1, len(P)):
            (x1, y1), (x2, y2) = P[i], P[j]
            a, b = y2 - y1, x1 - x2                      # line a x + b y = c through both
            g = gcd(a, b)
            if g == 0: continue
            a, b = a // g, b // g; c = a * x1 + b * y1
            if sum(1 for x, y in P if a * x + b * y == c) >= 3: Es.add(a * a + a * b + b * b)
    return Es

def refine(B):
    """coprime basis of a list of integers > 1"""
    B = sorted({b for b in B if b > 1})
    i = 0
    while i < len(B):
        j = i + 1; split = False
        while j < len(B):
            g = gcd(B[i], B[j])
            if g > 1:
                a, b = B[i], B[j]
                B = sorted(({x for k, x in enumerate(B) if k not in (i, j)} | {g, a // g, b // g}) - {1})
                split = True; break
            j += 1
        if split: i = 0
        else: i += 1
    return B

GP = "gp"; TLIM = 600; SEED = []; SEEDPROD = 1

def gp_factor(pieces):
    src = "\n".join(f'r=iferr(alarm({TLIM},factor({c})),e,"TIMEOUT"); if(type(r)=="t_ERROR"||type(r)=="t_STR",print("TIMEOUT"),'
                    f'print([Vec(r[,1]),Vec(r[,2]),apply(x->isprime(x),Vec(r[,1]))]))' for c in pieces)
    out = subprocess.run([GP, "-q", "-D", "parisizemax=2000000000", "-D", "threadsizemax=1000000000"], input=src, capture_output=True, text=True).stdout.split("\n")
    out = [l for l in out if l.strip()]
    res = []
    for l in out[:len(pieces)]:
        if "TIMEOUT" in l: res.append(None); continue
        ps, es, pp = eval(l.replace(";", ","))
        res.append(None if not all(pp) else list(zip(ps, es)))
    return res + [None] * (len(pieces) - len(res))

def job(args):
    n, pts = args
    s_vals = {abs(x + y) for x, y in pts}
    pieces = [gcd(q, n) for q in s_vals | {n // s for s in s_vals} | lines_E(pts)]
    B = refine(pieces + [n])
    F = {}
    todo = []
    for b in B:
        e, t = 0, n
        while t % b == 0: t //= b; e += 1
        if not e: continue
        g = gcd(b, SEEDPROD) if SEED else 1               # known primes first (one gcd against their product)
        if g > 1:
            for p in SEED:
                if g % p == 0:
                    while b % p == 0: b //= p; F[p] = F.get(p, 0) + e
        if b > 1: todo.append((b, e))
    left = []
    for (b, e), fac in zip(todo, gp_factor([b for b, e in todo])):
        if fac is None: left.append((b, e)); continue
        for p, ee in fac: F[p] = F.get(p, 0) + ee * e
    if left and SEED:                                    # timed out: divide by known primes, then try again
        rest = []
        for b, e in left:
            for p in SEED:
                if b % p == 0:
                    while b % p == 0: b //= p; F[p] = F.get(p, 0) + e
            if b > 1: rest.append((b, e))
        left = []
        if rest:
            for (b, e), fac in zip(rest, gp_factor([b for b, e in rest])):
                if fac is None: left.append((b, e)); continue
                for p, ee in fac: F[p] = F.get(p, 0) + ee * e
    left = [b for b, e in left]
    if left: return n, None, left
    prod = 1
    for p, e in F.items(): prod *= p ** e
    if prod != n: return n, None, ["BUG"]
    return n, sorted(F.items()), None

def init(gp, tlim, seed):
    global GP, TLIM, SEED, SEEDPROD
    GP, TLIM, SEED = gp, tlim, seed
    SEEDPROD = 1
    for p in seed: SEEDPROD *= p

def read_seed(fn):
    ps = set()
    txt = open(fn).read()
    if fn.endswith(".json"):
        ps |= {int(m) for m in re.findall(r'"(\d{6,})"', txt)}
    elif re.search(r"^\d+: \d", txt, re.M):                 # CADO run.sh output: N: p1 p2 ...
        for l in txt.splitlines():
            if ": " in l and "TIMEOUT" not in l: ps |= {int(m) for m in l.split(":", 1)[1].split()}
    else:
        ps |= {int(m) for m in re.findall(r"(\d{6,})\^\d+", txt)}
    return ps

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("lists", nargs="+"); ap.add_argument("--out", required=True)
    ap.add_argument("--seed", nargs="*", default=[]); ap.add_argument("--skip", nargs="*", default=[])
    ap.add_argument("--tlim", type=int, default=600); ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--maxdig", type=int, default=10**6); ap.add_argument("--gp", default="gp")
    A = ap.parse_args(); t0 = time.time()
    done = set()
    for fn in A.skip:
        for l in open(fn):
            g = l.split(";")
            if g[0].isdigit() and len(g) > 1 and g[1] != "?": done.add(int(g[0]))
    seed = set()
    for fn in A.seed: seed |= read_seed(fn)
    seed = sorted(seed)
    jobs, seen = [], set()
    for fn in A.lists:
        for l in open(fn):
            f = l.rstrip("\n").split(";")
            if not f[0].isdigit() or f[1] == ">=4": continue           # uncounted numbers are not certified
            n = int(f[0])
            if n in done or n in seen or len(f[0]) > A.maxdig: continue
            seen.add(n); jobs.append((n, [tuple(map(int, p.split(":"))) for p in f[2].split(",")]))
    jobs.sort(key=lambda j: j[0])
    print(f"{len(jobs)} numbers to factor ({len(done)} skipped), {len(seed)} seed primes", flush=True)
    ok = bad = 0
    with open(A.out, "a") as fo, Pool(A.procs, initializer=init, initargs=(A.gp, A.tlim, seed)) as P:
        for i, (n, F, left) in enumerate(P.imap_unordered(job, jobs, chunksize=4), 1):
            if F is None:
                bad += 1; fo.write(f"{n};?;{','.join(map(str, left))}\n")
            else:
                ok += 1; fo.write(f"{n};" + "*".join(f"{p}^{e}" for p, e in F) + "\n")
            fo.flush()
            if i % 500 == 0 or i == len(jobs):
                print(f"{i}/{len(jobs)}: {ok} factored, {bad} left, {time.time() - t0:.0f} s", flush=True)

if __name__ == "__main__":
    main()
