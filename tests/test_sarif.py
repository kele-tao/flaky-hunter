"""SARIF report: structure, locations, fingerprints and CLI wiring."""

from __future__ import annotations

import json

from flaky_hunter.analysis import analyse_runs
from flaky_hunter.cli import main
from flaky_hunter.model import Run, make_case
from flaky_hunter.report_sarif import render_sarif


def _analysis(*, flaky: bool = True, name: str = "test_timeout", message: str = "socket.timeout"):
    runs = []
    for index in range(12):
        run = Run(run_id=f"run-{index:03d}", ts=f"2026-01-{index + 1:02d}T09:00:00Z")
        outcome = "fail" if flaky and index % 2 else "pass"
        case = make_case(
            run_id=run.run_id,
            ts=run.ts,
            classname="tests.test_api",
            name=name,
            outcome=outcome,
            duration=30.0,
            message=message if outcome == "fail" else "",
        )
        case.seq = index
        run.cases.append(case)
        runs.append(run)
    return analyse_runs(runs)


def test_sarif_document_shape_and_result_fields():
    doc = json.loads(render_sarif(_analysis()))
    assert doc["version"] == "2.1.0"
    assert doc["$schema"].endswith("sarif-2.1.0.json")
    run = doc["runs"][0]
    driver = run["tool"]["driver"]
    assert driver["name"] == "flaky-hunter"
    assert driver["rules"][0]["id"] == "FH001"
    assert driver["rules"][0]["defaultConfiguration"]["level"] == "warning"

    results = run["results"]
    assert len(results) == 1
    result = results[0]
    assert result["ruleId"] == "FH001"
    assert result["level"] == "warning"
    assert "test_timeout" in result["message"]["text"]
    assert "score" in result["message"]["text"]
    location = result["locations"][0]["physicalLocation"]
    assert location["artifactLocation"]["uri"] == "tests/test_api.py"
    assert location["region"]["startLine"] == 1
    assert result["properties"]["runs"] == 12
    assert result["properties"]["failures"] == 6
    assert len(result["partialFingerprints"]["flakyHunter/v1"]) == 16


def test_sarif_is_deterministic():
    assert render_sarif(_analysis()) == render_sarif(_analysis())


def test_sarif_is_empty_when_nothing_is_flaky():
    doc = json.loads(render_sarif(_analysis(flaky=False)))
    run = doc["runs"][0]
    assert run["results"] == []
    assert run["tool"]["driver"]["rules"][0]["id"] == "FH001"


def test_sarif_omits_locations_for_ids_without_a_file():
    runs = []
    for index in range(12):
        run = Run(run_id=f"run-{index:03d}", ts=f"2026-01-{index + 1:02d}T09:00:00Z")
        case = make_case(
            run_id=run.run_id,
            ts=run.ts,
            classname="",
            name="bare_test",
            outcome="fail" if index % 2 else "pass",
        )
        case.seq = index
        run.cases.append(case)
        runs.append(run)
    doc = json.loads(render_sarif(analyse_runs(runs)))
    result = doc["runs"][0]["results"][0]
    assert result["properties"]["testId"] == "bare_test"
    assert "locations" not in result


def test_sarif_keeps_unicode_test_names():
    doc = json.loads(render_sarif(_analysis(name="test_\u4e2d\u6587_\U0001f600")))
    result = doc["runs"][0]["results"][0]
    assert "test_\u4e2d\u6587_\U0001f600" in result["message"]["text"]
    assert result["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] == (
        "tests/test_api.py"
    )


def _tree(tmp_path, runs: int = 8):
    directory = tmp_path / "results"
    directory.mkdir(exist_ok=True)
    for index in range(runs):
        body = (
            '<testcase classname="tests.test_api" name="test_flaky" time="1.0">'
            + ('<failure message="socket.timeout: 30.0s"/>' if index % 2 == 0 else "")
            + "</testcase>"
            + '<testcase classname="tests.test_api" name="test_ok" time="1.0"/>'
        )
        xml = (
            f'<testsuite name="pytest" timestamp="2026-01-{index + 1:02d}T09:00:00Z">'
            + body
            + "</testsuite>"
        )
        (directory / f"run-{index + 1:04d}.xml").write_text(xml, encoding="utf-8")
    return directory


def test_sarif_cli_writes_file_and_exits_1(tmp_path):
    results = _tree(tmp_path)
    out = tmp_path / "flaky.sarif"
    code = main(["report", str(results), "--format", "sarif", "-o", str(out)])
    assert code == 1
    doc = json.loads(out.read_text(encoding="utf-8"))
    assert doc["version"] == "2.1.0"
    assert len(doc["runs"][0]["results"]) == 1
    assert doc["runs"][0]["results"][0]["properties"]["testId"].endswith("test_flaky")


def test_sarif_cli_prints_to_stdout(tmp_path, capsys):
    results = _tree(tmp_path)
    code = main(["report", str(results), "--format", "sarif"])
    doc = json.loads(capsys.readouterr().out)
    assert code == 1
    assert doc["runs"][0]["tool"]["driver"]["name"] == "flaky-hunter"
