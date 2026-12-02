"""dashboard.py: one offline HTML page from a finished run, source untouched."""
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import dashboard  # noqa: E402


def embedded(page):
    return json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', page, re.S).group(1))


def test_dashboard_after_apply(pipeline):
    corpus, out, _ = pipeline
    assert dashboard.main(["--out", str(out)]) == 0
    page = (out / "dashboard.html").read_text(encoding="utf-8")
    data = embedded(page)
    assert data["applied"] and len(data["decisions"]) == data["files"]
    assert data["conflicts"] and all(c["reviewed"] for c in data["clusters"] if c["queued"])


def test_dashboard_after_analyze_only(corpus, tmp_path):
    from conftest import run

    out = tmp_path / "out"
    out.mkdir()
    (out / "config.yaml").write_text("embedding_backend: tfidf\n", encoding="utf-8")
    run("analyze", "--source", str(corpus), "--out", str(out))
    target = tmp_path / "x" / "d.html"
    dashboard.main(["--out", str(out), "--file", str(target)])
    data = embedded(target.read_text(encoding="utf-8"))
    assert not data["applied"] and data["decisions"] == []
    assert not any(c["reviewed"] for c in data["clusters"])


def test_dashboard_escapes_script_close(tmp_path):
    out = tmp_path / "out"
    (out / ".docs-curator").mkdir(parents=True)
    (out / ".docs-curator" / "decisions.jsonl").write_text(
        json.dumps({"path": "</script><b>.md", "action": "include", "reason": "x"}) + "\n", encoding="utf-8")
    dashboard.main(["--out", str(out)])
    page = (out / "dashboard.html").read_text(encoding="utf-8")
    assert page.count("</script>") == 2
    assert embedded(page)["decisions"][0]["path"] == "</script><b>.md"


def test_dashboard_needs_a_run(tmp_path):
    with pytest.raises(SystemExit):
        dashboard.main(["--out", str(tmp_path)])
