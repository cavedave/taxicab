#!/usr/bin/env python3
"""check_lists.py -- stand-alone check of the coprime cabtaxi lists (plain Python 3.8+, no packages).

For every line n;k;x:y,...;source of the three lists it checks:
  - x^3 + y^3 = n and gcd(x, y) = 1 for every listed pair;
  - the pairs are distinct (x:y and y:x count once);
  - the number of pairs equals k (k = '4' or '5'), or is at least 4 when k = '>=4';
then prints the summary numbers quoted in the README (totals, the exhaustive range n <= 2.5e23, digit ranges,
overlaps). It fails (exit 1) on any bad line or missing file.

Usage: python3 check_lists.py [catalogue five_ways four_ways]
       (default: a047697_catalogue.txt five_ways_all.txt four_ways_generated.txt in the current folder)
"""
import sys
from collections import Counter
from math import gcd

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)          # Python >= 3.11 limits int <-> str conversion; the lists reach 2,095 digits
B = 25 * 10**22                            # the exhaustive search covers 0 < n <= 2.5e23


def load(fn):
    rows, bad = {}, 0
    with open(fn) as f:
        for i, line in enumerate(f, 1):
            if not line[0].isdigit():
                continue
            p = line.rstrip("\n").split(";")
            n, k = int(p[0]), p[1]
            pairs = [tuple(map(int, t.split(":"))) for t in p[2].split(",")]
            reps = {tuple(sorted(xy)) for xy in pairs}
            ok = (len(reps) == len(pairs)
                  and all(x**3 + y**3 == n and gcd(x, y) == 1 for x, y in pairs)
                  and (len(reps) >= 4 if k == ">=4" else k.isdigit() and len(reps) == int(k)))
            if not ok:
                bad += 1
                print(f"BAD {fn} line {i}: n = {p[0][:30]}...", file=sys.stderr)
            if n in rows:
                bad += 1
                print(f"BAD {fn} line {i}: n listed twice", file=sys.stderr)
            rows[n] = (k, reps)
    return rows, bad


def main():
    files = sys.argv[1:] or ["a047697_catalogue.txt", "five_ways_all.txt", "four_ways_generated.txt"]
    if len(files) != 3:
        sys.exit(__doc__)
    names = ["catalogue", "five-ways", "four-ways"]
    data, nbad = [], 0
    for nm, fn in zip(names, files):
        rows, bad = load(fn)
        data.append(rows)
        nbad += bad
        digits = [len(str(n)) for n in rows]
        print(f"{nm:10s} {fn}: {len(rows):6d} numbers, k: {dict(sorted(Counter(k for k, _ in rows.values()).items()))}, "
              f"{min(digits)}-{max(digits)} digits, {bad} bad lines")
    C, F5, F4 = data
    le = Counter(k for n, (k, _) in C.items() if n <= B)
    print(f"exhaustive part (catalogue, n <= 2.5e23): {dict(sorted(le.items()))}; no k >= 6 anywhere: "
          f"{all(k in ('4', '5', '>=4') for D in data for k, _ in D.values())}")
    for nm, D in (("five-ways", F5), ("four-ways", F4)):
        ov = set(D) & set(C)
        same = all(C[n] == D[n] for n in ov)
        print(f"{nm} also in the catalogue: {len(ov)} ({sum(n <= B for n in ov)} with n <= 2.5e23), identical entries: {same}; "
              f"<= 2.5e23 but not in the catalogue: {sum(n <= B and n not in C for n in D)}")
        nbad += (not same) + sum(n <= B and n not in C for n in D)
    print(f"five-ways and four-ways lists share {len(set(F5) & set(F4))} numbers")
    nbad += len(set(F5) & set(F4))
    union = {}
    for D in data:
        for n, (k, _) in D.items():
            union[n] = k
    print(f"all three together: {len(union)} distinct numbers, k: {dict(sorted(Counter(union.values()).items()))}")
    print("ALL CHECKS PASSED" if nbad == 0 else f"FAILED: {nbad} problems")
    sys.exit(1 if nbad else 0)


if __name__ == "__main__":
    main()
