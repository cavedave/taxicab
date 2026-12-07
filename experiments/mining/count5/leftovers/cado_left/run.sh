#!/bin/bash
# Factor the composites in hard_parts.txt (one per line, smallest first) with CADO-NFS.
# Output: factors.txt lines "N: p1 p2 ..." (TIMEOUT if every attempt failed). Resumable: numbers that already have
# factors are skipped; TIMEOUT lines are retried.
# Each number: CADO's default settings first; if that fails, again with polynomial selection shifted to another range
# (6 Dec 2026: some c90 numbers failed every time at lingen, "nlucky=0", with the default polynomial and worked with
# tasks.polyselect.admin=30000 admax=50000; a third range, 60000-90000, is tried if that fails too).
# Env: THREADS (default 32), TLIM seconds per attempt (default 10800), CADO (default ~/cado-nfs/cado-nfs.py),
# WORK (scratch directory, default ./cado_work), PORT (CADO server port, default 18001; params.c90 pins 8001,
# which another program on the workbench uses), LIST (default hard_parts.txt), KEEP=1 keeps CADO's work folders.
cd "$(dirname "$0")"
THREADS=${THREADS:-32}; TLIM=${TLIM:-10800}; PORT=${PORT:-18001}; LIST=${LIST:-hard_parts.txt}
CADO=${CADO:-$HOME/cado-nfs/cado-nfs.py}
[ -x "$CADO" ] || { echo "no CADO-NFS at $CADO"; exit 1; }
echo "== start $(date), $THREADS threads, limit $TLIM s per attempt, list $LIST"
while read -r N; do
  [ -z "$N" ] && continue
  grep -q "^$N: [0-9]" factors.txt 2>/dev/null && continue          # resume (TIMEOUT lines are retried)
  sed -i "/^$N: TIMEOUT/d" factors.txt 2>/dev/null
  t0=$(date +%s); F=""; try=0
  for EXTRA in "" "tasks.polyselect.admin=30000 tasks.polyselect.admax=50000" "tasks.polyselect.admin=60000 tasks.polyselect.admax=90000"; do
    try=$((try + 1))
    WD="${WORK:-$PWD/cado_work}/${N:0:12}_$try"
    F=$(timeout "$TLIM" python3 "$CADO" "$N" server.port="$PORT" $EXTRA -t "$THREADS" --workdir "$WD" 2>"log_${N:0:12}_$try.txt" | tail -1)
    [ "${KEEP:-0}" = 1 ] || rm -rf "$WD"
    [ -n "$F" ] && break
  done
  if [ -n "$F" ]; then echo "$N: $F" >> factors.txt; else echo "$N: TIMEOUT" >> factors.txt; fi
  echo "${#N} digits: $(( $(date +%s) - t0 )) s  attempt $try  ${F:-TIMEOUT}"
done < "$LIST"
echo "== done $(date)"
