#!/usr/bin/env bash
# B-110: the no-secret-shapes scout still catches every key shape (fixtures built at run time),
# and its own files hold no key-shaped text.
set -u
cd "$(dirname "$0")/.." || exit 2
export PYTHONDONTWRITEBYTECODE=1
d=.wheel/scouts/no-secret-shapes-in-tree
pat=$(python3 -B -c 'import json,sys;print(json.load(open(sys.argv[1]))["checks"][0]["cmd"][2])' "$d/scout.json")
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
fail=0
f20=$(printf 'a%.0s' $(seq 1 40))
i=0
p1=s; p2=gh; p3=github; p4=AK; p5=AI; p6=xo; p7=ey; p8=BEG; p9=sb
for body in "${p1}k-$f20" "${p2}p_$f20" "${p3}_pat_$f20" "${p4}IA$(printf 'A%.0s' $(seq 1 16))" "${p5}za$f20" "${p6}xb-$(printf '1%.0s' $(seq 1 12))" "${p7}J$f20.${p7}Jx" "-----${p8}IN RSA PRIVATE KEY-----" "${p9}_secret_$f20"; do
  i=$((i+1)); printf 'x %s\n' "$body" > "$t/f$i.txt"
  grep -rIlE "$pat" "$t/f$i.txt" >/dev/null || { echo "MISS: shape $i not caught" >&2; fail=1; }
done
printf 'nothing here\n' > "$t/clean.txt"
grep -IlE "$pat" "$t/clean.txt" >/dev/null && { echo "false hit on clean file" >&2; fail=1; }
grep -rIlE "$pat" "$d" >/dev/null && { echo "scout files match their own pattern" >&2; fail=1; }
[ $fail -eq 0 ] && echo "scout_secret_shapes ok"
exit $fail
