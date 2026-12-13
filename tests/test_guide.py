import base64
import io
import json
import zipfile
from pathlib import Path

import httpx
import pytest

from aiactcheck.guide import SAMPLE, evaluate, pack, scan

RULES = json.loads(
    (Path(__file__).parents[1] / "config/rules-2026-12.json").read_text()
)


def test_unknown_is_not_low_risk_and_role_controls_checklist():
    assert (
        "Insufficient"
        in evaluate(RULES, dict.fromkeys(SAMPLE, "unknown"), "unknown")[0]
    )
    label, tasks = evaluate(
        RULES,
        {**SAMPLE, "annex": "yes", "exception": "yes", "profiling": "yes"},
        "deployer",
    )
    assert (
        "profiling" in label
        and any(26 in refs for _, refs in tasks)
        and not any(43 in refs for _, refs in tasks)
    )


def test_prohibition_precedes_other_tracks_and_gpai_is_separate():
    label, tasks = evaluate(
        RULES, {**SAMPLE, "prohibited": "yes", "annex": "yes", "gpai": "yes"}, "both"
    )
    assert "prohibited" in label and any(53 in refs for _, refs in tasks)


def test_exports_are_real_and_include_evidence_and_skeletons():
    label, md, pdf, buf = pack(
        RULES, SAMPLE, "provider", [("requirements.txt", "torch")]
    )
    assert (
        label == "Transparency duties may apply"
        and "article-50" in md
        and "torch" in md
        and pdf.startswith(b"%PDF")
    )
    with zipfile.ZipFile(io.BytesIO(buf)) as z:
        assert {"model-card.md", "data-sheet.md", "transparency-notice.md"} <= set(
            z.namelist()
        )
        assert b"[Owner to complete" in z.read("model-card.md")


def test_scan_only_reads_supported_files_without_executing_them():
    def handle(req):
        if req.url.path.endswith("app.py"):
            return httpx.Response(
                200,
                json={
                    "size": 30,
                    "type": "file",
                    "content": base64.b64encode(b"import torch\n").decode(),
                },
            )
        return httpx.Response(404)

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        assert scan("example/repo", client) == [("app.py", "torch")]
        with pytest.raises(ValueError):
            scan("https://example.test/data", client)


@pytest.mark.parametrize("name", ["readme.md", "ReadMe.md", "README.MD"])
def test_preferred_readme_preserves_casing_within_request_budget(name):
    paths = []

    def handle(req):
        paths.append(req.url.path)
        if req.url.path == "/repos/example/repo/readme":
            return httpx.Response(
                200,
                json={
                    "type": "file",
                    "name": name,
                    "size": 5,
                    "content": base64.b64encode(b"torch").decode(),
                },
            )
        return httpx.Response(404)

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        assert scan("example/repo", client) == [(name, "torch")]
    assert len(paths) == 6


@pytest.mark.parametrize("status", [403, 429, 503])
def test_readme_api_errors_are_not_missing_files(status):
    def handle(req):
        return httpx.Response(status if req.url.path.endswith("/readme") else 404)

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        with pytest.raises(ValueError, match=f"HTTP {status}"):
            scan("example/repo", client)
