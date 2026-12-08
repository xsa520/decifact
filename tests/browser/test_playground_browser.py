"""Gate B cases B1-B13 in a real Chromium (see conftest.py for how to run).

Cases B9 and B10 use Playwright request interception to produce a 500 and
a non-JSON 200; they test the page's handling, not a real server failure.
B11 uses a real local server that sends no CORS headers.

Every case declares its evidence source with @pytest.mark.network_mode:
real (a POST /compare was observed and no interception was observed
through the registered Recorder.intercept mechanism), intercepted (every
POST /compare was fulfilled by Recorder.intercept) or none (no POST /compare
expected). conftest.py derives the mode from recorded events and fails the
case when it differs from the declaration.

network_mode="real" means that no interception was observed through the
registered Recorder.intercept mechanism. It does not independently prove that no other
interception mechanism was active. This classification relies on the current
test suite convention that all route interception passes through
Recorder.intercept.
"""
import json
import pathlib

import pytest

PLAYGROUND = pathlib.Path(__file__).resolve().parents[2] / "docs" / "playground.html"
FILE_URL = PLAYGROUND.as_uri()


def _open(page, target_port=None, url=FILE_URL):
    page.goto(url)
    if target_port is not None:
        page.fill("#api-base", f"http://127.0.0.1:{target_port}")
        page.click("#api-apply")
        assert page.text_content("#api-target") == f"http://127.0.0.1:{target_port}/compare"


def _set_runtime(page, which, value):
    page.fill(f"#runtime-{which}", value if isinstance(value, str) else json.dumps(value))


def _runtime(page, which):
    return json.loads(page.input_value(f"#runtime-{which}"))


def _compare(page):
    page.click("#compare-btn")
    page.wait_for_selector("#result:not(.hidden)")
    page.wait_for_function("!document.getElementById('compare-btn').disabled")
    return page.text_content("#result")


@pytest.mark.network_mode("none")
def test_b1_page_loads_without_errors_or_external_requests(page):
    page.goto(FILE_URL)
    assert page.title() == "Decifact Playground"
    assert page.is_visible("#compare-btn")
    assert [c for c in page.recorder.console if c["type"] in ("error", "pageerror")] == []
    assert [r["url"] for r in page.recorder.requests] == [FILE_URL]


@pytest.mark.network_mode("real")
def test_b2_default_target_and_real_request(page, api_port):
    page.goto(FILE_URL)
    assert page.text_content("#api-target") == "http://127.0.0.1:8000/compare"
    _open(page, api_port)
    a, b = _runtime(page, "a"), _runtime(page, "b")
    _compare(page)
    sent = page.recorder.api_requests()
    assert len(sent) == 1
    assert sent[0]["url"] == f"http://127.0.0.1:{api_port}/compare"
    assert sent[0]["headers"]["content-type"] == "application/json"
    assert json.loads(sent[0]["post_data"]) == {"runtime_a": a, "runtime_b": b}
    assert any(r["url"].endswith("/compare") and r["status"] == 200 for r in page.recorder.responses)


def _api_responses(page):
    return [r for r in page.recorder.responses if r["url"].endswith("/compare") and r["method"] == "POST"]


def _compare_expecting_failure(page):
    """Click Compare and wait for Chromium's own requestfailed event."""
    with page.expect_event("requestfailed",
                           lambda r: r.url.endswith("/compare") and r.method == "POST") as info:
        page.click("#compare-btn")
    page.wait_for_selector("#result:not(.hidden)")
    page.wait_for_function("!document.getElementById('compare-btn').disabled")
    return info.value, page.text_content("#result")


def _response_json(page, action):
    with page.expect_response(lambda r: r.url.endswith("/compare") and r.request.method == "POST") as info:
        action()
    return info.value.json()


@pytest.mark.network_mode("real")
def test_b3_admitted_default_example_routes_to_human_review(page, api_port):
    _open(page, api_port)
    data = _response_json(page, lambda: page.click("#compare-btn"))
    page.wait_for_selector("#result:not(.hidden)")
    text = page.text_content("#result")
    assert data["admission_status"] == "ADMITTED"
    assert data["comparability_classification"] is None
    assert data["routing"] == "HUMAN_REVIEW_REQUIRED"
    assert "HUMAN_REVIEW_REQUIRED" in text
    for label in ("EQUIVALENT", "FORMALLY_INCOMPARABLE"):
        assert page.text_content(".classification") != label


@pytest.mark.network_mode("real")
def test_b4_different_references_no_determination(page, api_port):
    _open(page, api_port)
    a, b = _runtime(page, "a"), _runtime(page, "b")
    a["authority_context"]["policy_reference"] = "Std-A-2025"
    b["authority_context"]["policy_reference"] = "Std-A-2026"
    _set_runtime(page, "a", a)
    _set_runtime(page, "b", b)
    data = _response_json(page, lambda: page.click("#compare-btn"))
    page.wait_for_selector("#result:not(.hidden)")
    assert data["comparability_classification"] is None
    assert page.text_content(".classification") == "HUMAN_REVIEW_REQUIRED"
    assert "differ" in page.text_content("#result")
    assert "FORMALLY_INCOMPARABLE" not in page.text_content("#result")


@pytest.mark.network_mode("real")
def test_b5_missing_field_not_admitted(page, api_port):
    _open(page, api_port)
    b = _runtime(page, "b")
    del b["authority_context"]["execution_context"]
    _set_runtime(page, "b", b)
    text = _compare(page)
    assert page.text_content(".classification") == "NOT_ADMITTED"
    assert "runtime_b.authority_context.execution_context" in text


@pytest.mark.network_mode("none")
def test_b6_invalid_json_sends_no_request(page, api_port):
    _open(page, api_port)
    _set_runtime(page, "a", "{not json")
    text = _compare(page)
    assert "Invalid JSON in Runtime A" in text
    assert page.recorder.api_requests() == []


@pytest.mark.network_mode("real")
def test_b7_http_422_shown_as_text_not_html(page, api_port):
    _open(page, api_port)
    dialogs = []
    page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
    a = _runtime(page, "a")
    a["decision"] = ["<img src=x onerror=alert(1)>"]
    _set_runtime(page, "a", a)
    text = _compare(page)
    assert "Request rejected by the API (HTTP 422)" in text
    assert "<img src=x onerror=alert(1)>" in text
    assert page.query_selector("#result img") is None
    assert dialogs == []


@pytest.mark.network_mode("real")
def test_b8_api_not_running(page):
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        closed_port = s.getsockname()[1]
    _open(page, closed_port)
    failed, text = _compare_expecting_failure(page)
    assert failed.failure == "net::ERR_CONNECTION_REFUSED"
    assert page.recorder.failed == [{"method": "POST", "url": f"http://127.0.0.1:{closed_port}/compare",
                                     "failure": "net::ERR_CONNECTION_REFUSED"}]
    assert _api_responses(page) == []
    assert f"Could not reach http://127.0.0.1:{closed_port}/compare" in text
    assert "Possible causes" in text
    assert len(page.recorder.api_requests()) == 1


@pytest.mark.network_mode("intercepted")
def test_b9_http_500_intercepted(page, api_port):
    _open(page, api_port)
    page.recorder.intercept(page, "**/compare",
                            status=500, body="boom", headers={"Access-Control-Allow-Origin": "*"})
    text = _compare(page)
    assert "API server error (HTTP 500): boom" in text
    # An HTTP 500 is a response, not a failed request, and it came from the route.
    assert page.recorder.failed == []
    assert [(r["status"], r["source"]) for r in _api_responses(page)] == [(500, "intercepted")]


@pytest.mark.network_mode("intercepted")
def test_b10_non_json_200_intercepted(page, api_port):
    _open(page, api_port)
    page.recorder.intercept(page, "**/compare",
                            status=200, body="<html>not json</html>", content_type="text/html",
                            headers={"Access-Control-Allow-Origin": "*"})
    text = _compare(page)
    assert "is not valid JSON" in text
    assert "Could not reach" not in text
    assert page.recorder.failed == []
    assert [(r["status"], r["source"]) for r in _api_responses(page)] == [(200, "intercepted")]


@pytest.mark.network_mode("real")
def test_b11a_cross_origin_page_with_cors_allowed(page, api_port, static_port):
    # Playground served from http://localhost:<static>; API on 127.0.0.1.
    _open(page, api_port, url=f"http://localhost:{static_port}/playground.html")
    data = _response_json(page, lambda: page.click("#compare-btn"))
    assert data["routing"] == "HUMAN_REVIEW_REQUIRED"


@pytest.mark.network_mode("real")
def test_b11b_cors_blocked_is_reported_as_unreachable_with_causes(page, no_cors_port):
    _open(page, no_cors_port)
    failed, text = _compare_expecting_failure(page)
    assert failed.failure == "net::ERR_FAILED"
    assert page.recorder.failed == [{"method": "POST", "url": f"http://127.0.0.1:{no_cors_port}/compare",
                                     "failure": "net::ERR_FAILED"}]
    assert _api_responses(page) == []
    assert "Could not reach" in text
    assert "CORS" in text
    assert any("CORS" in c["text"] or "Access-Control" in c["text"] for c in page.recorder.console)


@pytest.mark.network_mode("real")
def test_b12_double_click_sends_one_request(page, api_port):
    _open(page, api_port)
    page.evaluate("() => { const b = document.getElementById('compare-btn'); b.click(); b.click(); }")
    page.wait_for_selector("#result:not(.hidden)")
    page.wait_for_function("!document.getElementById('compare-btn').disabled")
    assert len(page.recorder.api_requests()) == 1


@pytest.mark.network_mode("none")
def test_b13_api_target_validation(page):
    page.goto(FILE_URL)
    rejected = [
        "https://127.0.0.1:8000",
        "http://example.com:8000",
        "http://127.0.0.1.example.com:8000",
        "http://localhost.example.com:8000",
        "http://127.0.0.1@example.com:8000",
        "http://localhost:8000@example.com",
        "http://127.0.0.1:8000/other",
        "http://127.0.0.1:8000/?x=1",
        "http://127.0.0.1:8000/#x",
        "http://127.0.0.1",
        "http://127.0.0.1:0",
        "http://127.0.0.1:70000",
        "http://[::1]:8000",
        "javascript:alert(1)",
        "127.0.0.1:8000",
        "",
    ]
    for value in rejected:
        page.fill("#api-base", value)
        page.click("#api-apply")
        assert page.text_content("#api-target") == "http://127.0.0.1:8000/compare", value
        assert page.text_content("#api-target-error"), value
    accepted = {
        "http://127.0.0.1:9000": "http://127.0.0.1:9000/compare",
        "http://localhost:8123/": "http://localhost:8123/compare",
        " http://LOCALHOST:8001 ": "http://localhost:8001/compare",
    }
    for value, expected in accepted.items():
        page.fill("#api-base", value)
        page.click("#api-apply")
        assert page.text_content("#api-target") == expected, value
        assert page.text_content("#api-target-error") == "", value
    assert page.recorder.api_requests() == []
