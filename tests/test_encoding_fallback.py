"""Legacy consoles: glyphs degrade to ASCII instead of raising UnicodeEncodeError."""

from __future__ import annotations

from flaky_hunter.analysis import analyse_runs
from flaky_hunter.ansi import ASCII_GLYPHS, Painter, unicode_glyphs
from flaky_hunter.cli import main
from flaky_hunter.formatting import history_glyphs, truncate
from flaky_hunter.model import Run, make_case
from flaky_hunter.terminal import render_analyze

NO_COLOUR = Painter(False)


class _FakeStream:
    def __init__(self, encoding: str) -> None:
        self.encoding = encoding


def _analysis():
    runs = []
    for index in range(10):
        run = Run(run_id=f"run-{index:03d}", ts=f"2026-01-{index + 1:02d}T09:00:00Z")
        case = make_case(
            run_id=run.run_id,
            ts=run.ts,
            classname="tests.test_api",
            name="test_timeout",
            outcome="fail" if index % 2 else "pass",
            duration=1.0,
            message="socket.timeout",
        )
        case.seq = index
        run.cases.append(case)
        runs.append(run)
    return analyse_runs(runs)


def test_unicode_glyphs_checks_the_stream_encoding():
    assert unicode_glyphs(_FakeStream("utf-8")) is True
    assert unicode_glyphs(_FakeStream("cp936")) is False
    assert unicode_glyphs(_FakeStream("ascii")) is False


def test_terminal_falls_back_to_ascii_glyphs(monkeypatch):
    monkeypatch.setattr("flaky_hunter.terminal.unicode_glyphs", lambda: False)
    monkeypatch.setattr("flaky_hunter.formatting.unicode_glyphs", lambda: False)
    text = render_analyze(_analysis(), NO_COLOUR, elapsed_ms=5)
    assert "\u2717" not in text
    assert "\u2500" not in text
    assert "\u258d" not in text
    assert "X" in text
    assert "\u2026" not in text


def test_history_glyphs_use_the_ascii_table(monkeypatch):
    monkeypatch.setattr("flaky_hunter.formatting.unicode_glyphs", lambda: False)
    assert history_glyphs(["pass", "fail", "skip"]) == ASCII_GLYPHS["pass"] + "X."
    assert truncate("abcdef", 4) == "a..."


def test_explain_and_analyze_do_not_crash_on_a_narrow_encoding(tmp_path, capsys):
    results = tmp_path / "results"
    results.mkdir()
    for index in range(8):
        body = (
            '<testcase classname="tests.test_api" name="test_flaky" time="1.0">'
            + ('<failure message="socket.timeout: 30.0s"/>' if index % 2 == 0 else "")
            + "</testcase>"
        )
        (results / f"run-{index:04d}.xml").write_text(
            f'<testsuite timestamp="2026-01-{index + 1:02d}T09:00:00Z">{body}</testsuite>',
            encoding="utf-8",
        )
    assert main(["analyze", str(results), "--color", "never"]) in (0, 1)
    assert main(["explain", "test_flaky", "--results", str(results), "--color", "never"]) in (0, 1)
    assert "Traceback" not in capsys.readouterr().err
