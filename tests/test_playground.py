"""Static regression checks for docs/playground.html rendering safety.

The repository has no JavaScript test runner, so these checks read the
page source. Error messages can echo user input (FastAPI 422 details
include submitted values), so they must be rendered as text only.
"""

import re
from pathlib import Path

PLAYGROUND = Path(__file__).resolve().parent.parent / "docs" / "playground.html"


def _function_body(source: str, name: str) -> str:
    match = re.search(r"function " + name + r"\([^)]*\) \{", source)
    assert match, name
    depth = 0
    for index in range(match.end() - 1, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[match.end():index]
    raise AssertionError(f"unterminated function {name}")


def test_show_error_renders_text_only():
    body = _function_body(PLAYGROUND.read_text(encoding="utf-8"), "showError")
    assert "innerHTML" not in body
    assert "insertAdjacentHTML" not in body
    assert "textContent" in body


def test_server_error_detail_goes_through_show_error():
    source = PLAYGROUND.read_text(encoding="utf-8")
    assert "showError(\"Server error (\" + response.status + \"): \" + detail)" in source


def test_inner_html_only_in_escaping_renderer():
    source = PLAYGROUND.read_text(encoding="utf-8")
    script = source[source.index("<script>"):]
    assert script.count("innerHTML") == 1
    render = _function_body(script, "render")
    assert "innerHTML" in render
    # Every dynamic value in render() is escaped; cssClass comes from a fixed map.
    for value in ("label", "headline", "interpretation"):
        assert f"escapeHtml({value})" in render
    assert "listHtml(items)" in render
    assert "escapeHtml(item)" in _function_body(script, "listHtml")
