#!/usr/bin/env bash
# B-085: serve.py binds to loopback only and refuses paths outside viewer/.
set -u
cd "$(dirname "$0")/.." || exit 2
export PYTHONDONTWRITEBYTECODE=1
if [ -f .env.dev ] && grep -q '^PORT' .env.dev; then echo "FAIL: .env.dev sets PORT; test needs it unset" >&2; exit 1; fi
port=$(python3 -B -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
PORT=$port timeout 60 python3 -B serve.py >/dev/null 2>&1 &
pid=$!
trap 'kill $pid 2>/dev/null' EXIT
fail=0
for i in $(seq 1 50); do
  python3 -B -c "import socket;socket.create_connection(('127.0.0.1',$port),1)" 2>/dev/null && break
  sleep 0.1
done
# bound address: must be 127.0.0.1, never 0.0.0.0
listen=$(ss -ltn 2>/dev/null | awk -v p=":$port" '$4 ~ p"$" {print $4}')
if [ "$listen" != "127.0.0.1:$port" ]; then echo "FAIL: listening on '$listen', want 127.0.0.1:$port" >&2; fail=1; fi
out=$(python3 -B - <<PY
import http.client
def get(path):
    c=http.client.HTTPConnection("127.0.0.1",$port,timeout=5)
    c.request("GET",path); r=c.getresponse(); b=r.read(); return r.status,b
s,_=get("/")
print("ok" if s==200 else "bad-root-%d"%s)
for p in ["/../serve.py","/%2e%2e/serve.py","/%2e%2e%2fserve.py","/..%2fserve.py","/%2E%2E/%2E%2E/README.md","/../../etc/passwd","/%2e%2e/%2e%2e/%2e%2e/etc/passwd"]:
    s,b=get(p)
    if s==200 and (b"http.server" in b or b"Tracks" in b or b"root:" in b):
        print("leak "+p)
PY
)
echo "$out" | grep -q '^ok$' || { echo "FAIL: plain request to / not 200: $out" >&2; fail=1; }
echo "$out" | grep -q '^leak' && { echo "FAIL: path escape: $out" >&2; fail=1; }
[ $fail -eq 0 ] && echo "serve_safety: PASS"
exit $fail
