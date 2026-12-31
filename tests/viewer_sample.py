"""Browser test (B-243): Load Sample Track shows all 10 turns, both under
serve.py and with viewer/index.html opened from file://."""
import glob, http.client, os, pathlib, socket, subprocess, sys, time

sys.dont_write_bytecode = True
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parent.parent
sample = root / "samples" / "coding-session.jsonl"
TURNS = 10
fails = []

with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
server = subprocess.Popen(
    [sys.executable, "-B", str(root / "serve.py")],
    env={**os.environ, "PORT": str(port)},
    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

def status(method, path):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.request(method, path)
    r = c.getresponse()
    r.read()
    c.close()
    return r.status

def press_button(page, label, url):
    page.goto(url)
    page.click("#load-sample-track")
    try:
        page.wait_for_selector("#timeline-list li", timeout=5000)
    except Exception:
        fails.append(f"{label}: no rows: {page.inner_text('#status-message')} "
                     f"{page.inner_text('#source-message')}")
        return
    rows = page.locator("#timeline-list li").count()
    if rows != TURNS:
        fails.append(f"{label}: {rows} rows, want {TURNS}")

try:
    for _ in range(50):
        try:
            socket.create_connection(("127.0.0.1", port), 1).close()
            break
        except OSError:
            time.sleep(0.1)
    for method, path, want in [
        ("GET", "/samples/coding-session.jsonl", 200),
        ("HEAD", "/samples/coding-session.jsonl", 200),
        ("GET", "/samples/coding-session.jsonl?x=1", 200),
        ("GET", "/samples/", 404),
        ("GET", "/samples/no-such.jsonl", 404),
        ("GET", "/samples/coding%2Dsession.jsonl", 404),
        ("GET", "/samples/../serve.py", 404),
        ("GET", "/samples/../README.md", 404),
    ]:
        got = status(method, path)
        if got != want:
            fails.append(f"{method} {path}: {got}, want {want}")

    with sync_playwright() as p:
        exe = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium*/*/chrome-headless-shell"))
                     + glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium-*/*/chrome")))
        try:
            b = p.chromium.launch()
        except Exception:
            b = p.chromium.launch(executable_path=exe[-1])
        page = b.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        press_button(page, "serve.py", f"http://localhost:{port}/")
        press_button(page, "file://", (root / "viewer" / "index.html").as_uri())
        if page.evaluate("window.SAMPLE_TRACK_TEXT") != sample.read_bytes().decode("utf-8"):
            fails.append("viewer/sample-track.js text differs from samples/coding-session.jsonl")
        if errors:
            fails.append(f"page errors: {errors}")
        b.close()
finally:
    server.terminate()
    try:
        out = server.communicate(timeout=10)[0]
    except subprocess.TimeoutExpired:
        server.kill()
        out = server.communicate()[0]

first = (out.splitlines() or [""])[0]
if first != f"http://localhost:{port}":
    fails.append(f"serve.py first line is {first!r}, want http://localhost:{port}")

if fails:
    sys.exit("FAIL:\n  " + "\n  ".join(fails))
print(f"PASS: sample button shows {TURNS} turns under serve.py and from file://")
