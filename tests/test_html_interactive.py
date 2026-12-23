"""The HTML report is an interactive document that is still self-contained."""

from __future__ import annotations

import json
import re

from flaky_hunter.analysis import analyse_runs
from flaky_hunter.formatting import svg_sparkline
from flaky_hunter.model import Run, make_case
from flaky_hunter.report_html import render_html


def _analysis(message: str = "socket.timeout: 30.0s"):
    runs = []
    for index in range(12):
        run = Run(run_id=f"run-{index:03d}", ts=f"2026-01-{index + 1:02d}T09:00:00Z")
        for name, outcome, text in (
            ("test_timeout", "fail" if index % 2 else "pass", message),
            ("test_ok", "pass", ""),
            ("test_broken", "fail", "AssertionError: always"),
        ):
            case = make_case(
                run_id=run.run_id,
                ts=run.ts,
                classname="tests.test_api",
                name=name,
                outcome=outcome,
                duration=30.0,
                message=text,
            )
            case.seq = index
            run.cases.append(case)
        runs.append(run)
    return analyse_runs(runs)


def test_html_has_sortable_headers_search_and_verdict_filters():
    text = render_html(_analysis())
    assert 'id="board"' in text
    for key in ("rank", "test", "verdict", "score", "fail", "pfail", "p2f", "impact", "avg"):
        assert f'data-key="{key}"' in text
    assert 'id="q"' in text
    assert 'id="empty"' in text
    assert 'data-filter="all"' in text
    assert 'data-filter="flaky"' in text
    assert 'data-filter="broken"' in text


def test_html_rows_carry_sort_keys_and_expandable_evidence():
    text = render_html(_analysis())
    assert text.count('<tr class="detail"') == 2
    assert 'aria-expanded="false"' in text
    assert 'data-verdict="flaky"' in text
    assert 'data-score="0.' in text
    assert "wilson 95% bound" in text
    assert "recent failures" in text
    assert "socket.timeout: 30.0s" in text


def test_html_sparkline_titles_name_the_run():
    text = render_html(_analysis())
    assert "<title>run-001 - fail</title>" in text
    assert "<title>run-000 - pass</title>" in text


def test_html_has_theme_toggle_and_prefers_colour_scheme():
    text = render_html(_analysis())
    assert "id='theme'" in text
    assert "prefers-color-scheme" in text
    assert "data-theme" in text


def test_html_embedded_payload_is_valid_json_not_html_escaped():
    text = render_html(_analysis())
    match = re.search(r"window\.__FLAKY_HUNTER__=(.*?);</script>", text, re.S)
    assert match is not None
    payload = json.loads(match.group(1))
    assert payload["tests"] == 3
    assert "&quot;" not in match.group(1)


def test_html_escapes_script_breakers_in_failure_messages():
    text = render_html(_analysis(message="</script><img src=x onerror=alert(1)>"))
    assert text.count("</script>") == 3
    assert "&lt;/script&gt;" in text


def test_sparkline_labels_become_escaped_titles():
    svg = svg_sparkline(["pass", "fail"], labels=["run-1 - pass", "<b>bad</b>"])
    assert "<title>run-1 - pass</title>" in svg
    assert "<title>&lt;b&gt;bad&lt;/b&gt;</title>" in svg
