#!/usr/bin/env bash
# Paired A/B runner: runs each circuit's vtr_flow.sh on both sides at the same time.
#
# Usage: run_pairs.sh PAIRS_TSV DONE_CSV [SLOTS]
#   PAIRS_TSV : from make_pairs.py  (name  est_s  est_mem  A_script  B_script)
#   DONE_CSV  : appended per finished pair; also used to skip pairs already done (rc 0/0)
#   SLOTS     : concurrent pairs (default 1). Each pair uses ~2 threads and 2x the memory estimate.
# Side logs:   DONE_CSV.log gets timestamped START/EXIT lines for babysitting.
# Resumable:   rerun the same command after a crash; finished pairs are skipped.
set -u
[ "${1:-}" = "-h" ] && { sed -n '2,9p' "$0"; exit 0; }
PAIRS=${1:?pairs tsv}; DONE=${2:?done csv}; SLOTS=${3:-1}
LOG="$DONE.log"
[ -f "$DONE" ] || echo "name,rc_a,rc_b,wall_a,wall_b,rss_a_kb,rss_b_kb,finished_at" > "$DONE"

log() { echo "$(date +%FT%T) $*" | tee -a "$LOG" >&2; }

run_side() { # script timefile -> exit code of the flow
  local script=$1 tf=$2
  ( cd "$(dirname "$script")" && exec /usr/bin/time -f "%e %M" -o "$tf" bash "$script" >/dev/null 2>&1 )
}

run_pair() { # name A_script B_script
  local name=$1 A=$2 B=$3 ta tb rca rcb wa ra wb rb
  ta=$(mktemp) ; tb=$(mktemp)
  log "START $name"
  run_side "$A" "$ta" & local pa=$!
  run_side "$B" "$tb" & local pb=$!
  wait "$pa"; rca=$?
  wait "$pb"; rcb=$?
  read -r wa ra < <(tail -n1 "$ta") ; read -r wb rb < <(tail -n1 "$tb")
  rm -f "$ta" "$tb"
  { flock 9; echo "$name,$rca,$rcb,${wa:-},${wb:-},${ra:-},${rb:-},$(date +%FT%T)" >&9; } 9>>"$DONE"
  log "EXIT  $name rc=$rca/$rcb wall=${wa:-?}/${wb:-?}s"
}

# pairs still to run = not in DONE with rc_a=0 and rc_b=0
REMAINING=$(mktemp)
awk -F',' 'NR==FNR { if (FNR>1 && $2==0 && $3==0) done[$1]=1; next }
           BEGIN { } { split($0, f, "\t"); if (!(f[1] in done)) print }' "$DONE" "$PAIRS" > "$REMAINING"
total=$(wc -l < "$PAIRS"); todo=$(wc -l < "$REMAINING")
log "run_pairs: $todo of $total pairs remaining, $SLOTS concurrent"

running=0
while IFS=$'\t' read -r name est mem A B; do
  [ -z "$name" ] && continue
  run_pair "$name" "$A" "$B" &
  running=$((running+1))
  if [ "$running" -ge "$SLOTS" ]; then wait -n; running=$((running-1)); fi
done < "$REMAINING"
wait
rm -f "$REMAINING"
fails=$(awk -F',' 'NR>1 && ($2!=0 || $3!=0)' "$DONE" | wc -l)
log "run_pairs: finished; $fails rows with non-zero rc in $DONE"
