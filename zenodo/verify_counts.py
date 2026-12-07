#!/usr/bin/env python3
"""verify_counts.py -- recount the coprime representations of every listed n from its prime factorisation.

Inputs: a list (n;k;x:y,...;source) and factorisations (n;p1^e1*p2^e2*...). For each n with k = 4 or 5 it checks
  1. the factorisation multiplies to n and every factor is prime (PARI isprime if gp is found: a proof;
     otherwise a strong BPSW test: probable primes, no known counterexample);
  2. the exact number of coprime representations n = x^3 + y^3 equals k, and the listed pairs are among them.

The count (Theorem 5 of the paper): with s = x + y and t = x^2 - xy + y^2 = n / s, gcd(s, t) | 3, so every prime
power p^e of n with p = 1 (mod 3) lies wholly in s or wholly in t; 2 and primes p = 2 (mod 3) lie wholly in s;
if 3 | n then exactly 3^(v-1) of 3^v lies in s. So s = f * (a product of a subset of the split prime powers), with
f fixed, and s^3 <= 4n. Each such s gives a representation iff Q = (4n/s - s^2)/3 is a square m^2 with s = m (mod 2)
and gcd(x, y) = 1 for x, y = (s +- m)/2. Subsets are searched depth first with the bound s^3 <= 4n; numbers with
more than --maxsplit split primes use the meet-in-the-middle program mitm (mitm.c, built with
cc -O3 -o mitm mitm.c) when it is present, and are reported as skipped otherwise.

Usage: python3 verify_counts.py LIST FACTORISATIONS [--maxsplit 26] [--mitm ./mitm] [--procs 8]
"""
import argparse, os, shutil, subprocess, sys, time
from math import gcd, isqrt, log
from multiprocessing import Pool
if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)

# ---------- primality: strong BPSW (used only when gp is not available) ----------
def is_sprp(n, a):
    d, s = n - 1, 0
    while d % 2 == 0: d //= 2; s += 1
    x = pow(a, d, n)
    if x in (1, n - 1): return True
    for _ in range(s - 1):
        x = x * x % n
        if x == n - 1: return True
    return False

def jacobi(a, n):
    a %= n; r = 1
    while a:
        while a % 2 == 0:
            a //= 2
            if n % 8 in (3, 5): r = -r
        a, n = n, a
        if a % 4 == 3 and n % 4 == 3: r = -r
        a %= n
    return r if n == 1 else 0

def is_slprp(n):
    D = 5
    while jacobi(D, n) != -1:
        D = -D - 2 if D > 0 else -D + 2
        if D == 13 and isqrt(n) ** 2 == n: return False
    P, Q = 1, (1 - D) // 4
    d, s = n + 1, 0
    while d % 2 == 0: d //= 2; s += 1
    U, V, Qk = 0, 2, 1                                   # Lucas chain, binary from the top bit of d
    inv2 = (n + 1) // 2
    for bit in bin(d)[2:]:
        U, V = U * V % n, (V * V - 2 * Qk) % n; Qk = Qk * Qk % n
        if bit == "1":
            U, V = (P * U + V) * inv2 % n, (D * U + P * V) * inv2 % n; Qk = Qk * Q % n
    if U == 0 or V == 0: return True
    for _ in range(s - 1):
        V = (V * V - 2 * Qk) % n; Qk = Qk * Qk % n
        if V == 0: return True
    return False

def bpsw(n):
    if n < 2: return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0: return n == p
    return is_sprp(n, 2) and is_slprp(n)

def prove_primes(ps, gp):
    """{p: True/False}; PARI isprime if gp is given (a proof), else BPSW"""
    ps = sorted(set(ps))
    if not gp: return {p: bpsw(p) for p in ps}, "BPSW (probable primes)"
    res = {}
    for i in range(0, len(ps), 2000):
        part = ps[i:i + 2000]
        src = "\n".join(f"print(isprime({p}))" for p in part)
        out = subprocess.run([gp, "-q", "-D", "parisizemax=2000000000", "-D", "threadsizemax=1000000000"], input=src, capture_output=True, text=True).stdout.split()
        if len(out) != len(part): sys.exit("gp failed")
        res.update({p: o == "1" for p, o in zip(part, out)})
    return res, "PARI isprime (proved)"

# ---------- the count ----------
def split(n, F):
    f, pp = 1, []
    for p, e in F:
        if p % 3 == 1: pp.append(p ** e)
        elif p == 3: f *= 3 ** (e - 1)
        else: f *= p ** e
    return f, sorted(pp, reverse=True)

def rep_of(n, s):
    if s ** 3 > 4 * n: return None
    Q = 4 * (n // s) - s * s
    if Q % 3: return None
    Q //= 3; m = isqrt(Q)
    if m * m != Q or (s + m) % 2: return None
    x, y = (s + m) // 2, (s - m) // 2
    return (y, x) if gcd(x, y) == 1 and x ** 3 + y ** 3 == n else None

def count_dfs(n, f, pp):
    bound = 4 * n; found = set()
    rest = [1] * (len(pp) + 1)                           # not needed for the bound (all factors >= 1); kept simple
    def go(i, s):
        if s ** 3 > bound: return
        if i == len(pp):
            r = rep_of(n, s)
            if r: found.add(r)
            return
        go(i + 1, s * pp[i]); go(i + 1, s)
    go(0, f)
    return found

def primroot(q):
    fs = [p for p in range(2, q) if (q - 1) % p == 0 and all(p % r for r in range(2, p))]
    for g in range(2, q):
        if all(pow(g, (q - 1) // p, q) != 1 for p in fs): return g

def count_mitm(n, f, pp, mitm, procs=4, K=48):
    pp = sorted(pp); A, B = pp[0::2], pp[1::2]
    LB = log(4 * n) / 3 - log(f) + 1e-6
    qs, q = [], 5
    while len(qs) < K:
        if all(q % r for r in range(2, isqrt(q) + 1)) and n % q: qs.append(q)
        q += 1
    lines = [f"{len(A)} {len(B)} {len(qs)} {LB!r}"]; dl = []
    for q in qs:
        g = primroot(q); D = {}; x = 1
        for k in range(q - 1): D[x] = k; x = x * g % q
        inv3 = pow(3, -1, q); t = []; x = 1
        for k in range(q - 1):
            sq = f * x % q; v = (4 * (n % q) * pow(sq, -1, q) - sq * sq) * inv3 % q
            t.append(1 if v == 0 or pow(v, (q - 1) // 2, q) == 1 else 0); x = x * g % q
        lines.append(f"{q} " + " ".join(map(str, t))); dl.append(D)
    for v in A + B: lines.append(f"{log(v)!r} " + " ".join(str(dl[k][v % q]) for k, q in enumerate(qs)))
    inp = "\n".join(lines) + "\n"
    NA = 1 << len(A); step = (NA + procs - 1) // procs
    ps = [subprocess.Popen([mitm, str(i), str(min(i + step, NA))], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, text=True) for i in range(0, NA, step)]
    for p in ps: p.stdin.write(inp); p.stdin.close()
    found = set()
    for p in ps:
        for l in p.stdout.read().split("\n"):
            if not l.strip(): continue
            ma, mb = map(int, l.split()); s = f
            for i in range(len(A)):
                if ma >> i & 1: s *= A[i]
            for i in range(len(B)):
                if mb >> i & 1: s *= B[i]
            r = rep_of(n, s)
            if r: found.add(r)
        p.wait()
    return found

def check(job):
    n, k, listed, F, maxsplit, mitm = job
    f, pp = split(n, F)
    if len(pp) > maxsplit:
        if not mitm: return n, k, None, len(pp), listed
        found = count_mitm(n, f, pp, mitm)
    else:
        found = count_dfs(n, f, pp)
    return n, k, found, len(pp), listed

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("list"); ap.add_argument("factorisations")
    ap.add_argument("--maxsplit", type=int, default=26); ap.add_argument("--mitm", default="")
    ap.add_argument("--procs", type=int, default=8); ap.add_argument("--gp", default=shutil.which("gp") or "")
    A = ap.parse_args(); t0 = time.time()
    mitm = A.mitm if A.mitm and os.access(A.mitm, os.X_OK) else ""
    FAC = {}
    for l in open(A.factorisations):
        g = l.rstrip("\n").split(";")
        if g[0].isdigit() and len(g) == 2:
            FAC[int(g[0])] = [tuple(map(int, t.split("^"))) for t in g[1].split("*")]
    jobs, missing = [], 0
    for l in open(A.list):
        g = l.rstrip("\n").split(";")
        if not g[0].isdigit() or g[1] not in ("4", "5"): continue
        n = int(g[0])
        if n not in FAC: missing += 1; continue
        listed = {tuple(sorted(map(int, t.split(":")))) for t in g[2].split(",")}
        jobs.append((n, int(g[1]), listed, FAC[n], A.maxsplit, mitm))
    bad = 0
    for n, k, listed, F, _, _ in jobs:
        prod = 1
        for p, e in F: prod *= p ** e
        if prod != n: bad += 1; print(f"BAD product: {n}")
    isp, how = prove_primes([p for j in jobs for p, e in j[3]], A.gp)
    nonprime = [p for p, v in isp.items() if not v]
    bad += len(nonprime)
    for p in nonprime: print(f"BAD not prime: {p}")
    print(f"{len(jobs)} numbers with k = 4 or 5 and a factorisation ({missing} without one); products checked; "
          f"{len(isp)} distinct primes, {len(nonprime)} not prime, by {how}", flush=True)
    ok = skipped = 0; maxs = 0
    with Pool(A.procs) as P:
        for n, k, found, ns, listed in P.imap_unordered(check, jobs, chunksize=8):
            maxs = max(maxs, ns)
            if found is None: skipped += 1; continue
            if len(found) == k and listed <= found: ok += 1
            else: bad += 1; print(f"BAD count: n = {n}: listed k = {k}, counted {len(found)}, listed found: {listed <= found}")
    print(f"recounted: {ok} agree, {bad} problems, {skipped} skipped (more than {A.maxsplit} split primes and no mitm); "
          f"most split primes {maxs}; {time.time() - t0:.0f} s")
    print("ALL CHECKS PASSED" if bad == 0 and skipped == 0 and missing == 0 else "NOT COMPLETE" if bad == 0 else "FAILED")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
