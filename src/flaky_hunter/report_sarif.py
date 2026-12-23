"""SARIF 2.1.0 report: flaky tests as code-scanning findings.

GitHub's code scanning UI (and any SARIF consumer) reads this file, so a flaky
test shows up on the pull request that touched it instead of living only in a
CI log. Deterministic output: no timestamps, sorted keys, one result per flaky
test in impact order.
"""

from __future__ import annotations

import hashlib
import json

from . import __version__
from .analysis import Analysis
from .formatting import human_duration_or_na
from .stats import TestStats

RULE_ID = "FH001"
REPO_URL = "https://github.com/kele-tao/flaky-hunter"
SCHEMA_URL = "https://json.schemastore.org/sarif-2.1.0.json"


def _fingerprint(item: TestStats) -> str:
    """Stable identity for the finding: the test id, not the run it came from."""
    return hashlib.sha1(item.test_id.encode("utf-8")).hexdigest()[:16]


def _locations(item: TestStats) -> list[dict]:
    """Point at the file the test lives in, when the id carries a path."""
    path, separator, _ = item.test_id.partition("::")
    path = path.replace("\\", "/")
    if not separator or not path:
        return []
    return [
        {
            "physicalLocation": {
                "artifactLocation": {"uri": path},
                "region": {"startLine": 1},
            }
        }
    ]


def _result(item: TestStats) -> dict:
    message = (
        f"{item.test_id} is flaky: score {item.score:.2f}, "
        f"fails {item.failures}/{item.runs} runs, "
        f"average duration {human_duration_or_na(item.avg_duration)}, "
        f"impact {item.impact:.3f}."
    )
    result: dict = {
        "ruleId": RULE_ID,
        "ruleIndex": 0,
        "level": "warning",
        "message": {"text": message},
        "partialFingerprints": {"flakyHunter/v1": _fingerprint(item)},
        "properties": {
            "testId": item.test_id,
            "verdict": item.verdict,
            "score": round(item.score, 6),
            "failures": item.failures,
            "runs": item.runs,
            "failureRate": round(item.failure_rate, 6),
            "passToFail": round(item.chain.pass_to_fail, 6),
            "impact": round(item.impact, 6),
        },
    }
    locations = _locations(item)
    if locations:
        result["locations"] = locations
    return result


def _rule() -> dict:
    return {
        "id": RULE_ID,
        "name": "FlakyTest",
        "shortDescription": {"text": "Test fails intermittently instead of consistently"},
        "fullDescription": {
            "text": (
                "flaky-hunter scored this test at or above the flakiness threshold: "
                "sqrt(Wilson lower bound on the failure rate x Markov flip ratio), shrunk "
                "on small samples. Quarantine it or fix the shared root cause."
            )
        },
        "helpUri": REPO_URL + "#what-it-does",
        "defaultConfiguration": {"level": "warning"},
        "properties": {"tags": ["flaky-test", "test-health"]},
    }


def render_sarif(analysis: Analysis) -> str:
    """Render the flaky tests as one SARIF 2.1.0 run."""
    run = {
        "tool": {
            "driver": {
                "name": "flaky-hunter",
                "version": __version__,
                "informationUri": REPO_URL,
                "rules": [_rule()],
            }
        },
        "automationDetails": {"id": "flaky-hunter/analyze/"},
        "results": [_result(item) for item in analysis.flaky],
        "properties": {
            "runs": len(analysis.runs),
            "files": analysis.files,
            "results": analysis.cases,
            "tests": len(analysis.stats),
            "threshold": analysis.threshold,
            "window": {"first": analysis.first_ts, "last": analysis.last_ts},
        },
    }
    payload = {"$schema": SCHEMA_URL, "version": "2.1.0", "runs": [run]}
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"
