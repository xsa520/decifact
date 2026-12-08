"""Real-browser checks for docs/playground.html (Gate B, mode L).

Opt-in: these tests run only when DECIFACT_BROWSER_TESTS=1, so the default
`python -m pytest` run is unchanged. They need the Python `playwright`
package and a Chromium binary:

    pip install playwright
    DECIFACT_BROWSER_TESTS=1 python -m pytest tests/browser -q

If Playwright's own browser is not installed, point DECIFACT_CHROMIUM_PATH
at a Chromium executable. Evidence (screenshots, network log, console log)
is written to DECIFACT_BROWSER_EVIDENCE (default: browser-evidence/).
"""
import http.server
import json
import os
import pathlib
import socket
import subprocess
import sys
import threading
import time
import urllib.request

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
PLAYGROUND = REPO_ROOT / "docs" / "playground.html"

if os.environ.get("DECIFACT_BROWSER_TESTS") != "1":
    collect_ignore_glob = ["test_*.py"]


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def evidence_dir():
    path = pathlib.Path(os.environ.get("DECIFACT_BROWSER_EVIDENCE", REPO_ROOT / "browser-evidence"))
    path.mkdir(parents=True, exist_ok=True)
    return path


@pytest.fixture(scope="session")
def api_port():
    """A real Decifact API (uvicorn) started from this checkout."""
    port = _free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=REPO_ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    deadline = time.time() + 20
    while time.time() < deadline:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/openapi.json", timeout=1)
            break
        except Exception:
            time.sleep(0.2)
    else:
        proc.kill()
        raise RuntimeError("uvicorn did not start")
    yield port
    proc.terminate()
    proc.wait(timeout=10)


class _NoCorsHandler(http.server.BaseHTTPRequestHandler):
    """Answers like an API but sends no CORS headers, so a browser blocks it."""

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_POST(self):
        body = json.dumps({"admission_status": "ADMITTED"}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def no_cors_port():
    port = _free_port()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), _NoCorsHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield port
    server.shutdown()


@pytest.fixture(scope="session")
def static_port():
    """Serves docs/ over http://localhost:<port>, a different origin from the API."""
    port = _free_port()
    handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(  # noqa: E731
        *a, directory=str(PLAYGROUND.parent), **k)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    server.RequestHandlerClass.log_message = lambda *a: None
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield port
    server.shutdown()


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        kwargs = {}
        if os.environ.get("DECIFACT_CHROMIUM_PATH"):
            kwargs["executable_path"] = os.environ["DECIFACT_CHROMIUM_PATH"]
        b = p.chromium.launch(**kwargs)
        yield b
        b.close()


class Recorder:
    """Collects real network events and console messages for one page."""

    def __init__(self, page):
        self.requests = []
        self.responses = []
        self.failed = []
        self.console = []
        page.on("request", lambda r: self.requests.append(
            {"method": r.method, "url": r.url, "headers": r.headers, "post_data": r.post_data}))
        page.on("response", lambda r: self.responses.append({"url": r.url, "status": r.status}))
        page.on("requestfailed", lambda r: self.failed.append({"url": r.url, "failure": r.failure}))
        page.on("console", lambda m: self.console.append({"type": m.type, "text": m.text}))
        page.on("pageerror", lambda e: self.console.append({"type": "pageerror", "text": str(e)}))

    def api_requests(self, path="/compare"):
        return [r for r in self.requests if r["url"].endswith(path) and r["method"] == "POST"]


@pytest.fixture
def page(browser, evidence_dir, request):
    context = browser.new_context()
    pg = context.new_page()
    rec = Recorder(pg)
    pg.recorder = rec
    yield pg
    name = request.node.name.replace("/", "_")
    try:
        pg.screenshot(path=str(evidence_dir / f"{name}.png"), full_page=True)
    except Exception:
        pass
    (evidence_dir / f"{name}.json").write_text(json.dumps({
        "browser_version": browser.version,
        "requests": rec.requests,
        "responses": rec.responses,
        "failed": rec.failed,
        "console": rec.console,
    }, indent=2, default=str), encoding="utf-8")
    context.close()
