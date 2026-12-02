"""The HTML dashboard `apply` writes beside REPORT.md."""
import re
from html import unescape
from pathlib import Path

import dashboard
from conftest import decisions, run


def page_of(out):
    return (Path(out) / ".docs-curator/dashboard.html").read_text(encoding="utf-8")


def small_run(tmp_path, docs):
    src, out = tmp_path / "src", tmp_path / "out"
    src.mkdir()
    out.mkdir()
    (out / "config.yaml").write_text("embedding_backend: tfidf\n", encoding="utf-8")
    for name, text in docs.items():
        (src / name).write_text(text, encoding="utf-8")
    run("analyze", "--source", str(src), "--out", str(out))
    run("apply", "--source", str(src), "--out", str(out))
    return src, out


def table_rows(page):
    body = page.split('<table id="files">')[1].split("<tbody>")[1].split("</tbody>")[0]
    return [[unescape(re.sub("<[^>]+>", "", c)) for c in re.findall(r"<td>(.*?)</td>", r)]
            for r in re.findall(r"<tr>.*?</tr>", body)]


def test_every_decision_is_a_row(pipeline):
    _, out, _ = pipeline
    rows = table_rows(page_of(out))
    assert {r[0]: (r[1], r[2], r[3] or None) for r in rows} == decisions(out)


def test_conflicts_quotes_and_removed_files_are_shown(pipeline):
    _, out, _ = pipeline
    page = unescape(page_of(out))
    assert "The platform is guaranteed 99.9% monthly uptime." in page
    for path, (action, _, _) in decisions(out).items():
        if action == "exclude":
            assert page.count(f"<code>{path}</code>") >= 2, path  # a list entry and a table row


def test_page_is_self_contained(pipeline):
    _, out, _ = pipeline
    page = page_of(out)
    assert not re.search(r"(src|href)=[\"']?https?://|@import|url\([\"']?https?://", page)
    assert "default-src 'none'" in page and "{{" not in page


def test_document_text_is_escaped_and_never_expanded(tmp_path):
    _, out = small_run(tmp_path, {"a<img src=x>{{ROWS}}.md": "# Title\n\nA note about harbour cranes and tides.\n"})
    page = page_of(out)
    assert "<img" not in page and "a&lt;img src=x&gt;{{ROWS}}.md" in page
    assert len(table_rows(page)) == 1


def test_empty_sections_say_none(tmp_path):
    _, out = small_run(tmp_path, {"only.md": "# Only\n\nOne document about orchard irrigation schedules.\n"})
    page = page_of(out)
    assert 'Conflicts <span class="chip ok">0</span></h3>\n<p class="muted">none</p>' in page


def test_table_is_paged_by_50_with_all_rows_in_the_page(tmp_path):
    _, out = small_run(tmp_path, {f"f{i:03}.bin": "x" for i in range(120)})
    page = page_of(out)
    assert len(table_rows(page)) == 120 and "PAGE_SIZE = 50" in page
    assert 'class="off"' not in page  # without JavaScript every row shows


def test_apply_survives_a_dashboard_failure_and_drops_the_old_page(tmp_path, monkeypatch, capsys):
    src, out = small_run(tmp_path, {"only.md": "# Only\n\nOne document about orchard irrigation schedules.\n"})
    assert (out / ".docs-curator/dashboard.html").exists()

    def boom(**_):
        raise RuntimeError("boom")

    monkeypatch.setattr(dashboard, "render", boom)
    capsys.readouterr()
    run("apply", "--source", str(src), "--out", str(out))
    io = capsys.readouterr()
    assert "dashboard not written: boom" in io.err and "dashboard:" not in io.out
    assert not (out / ".docs-curator/dashboard.html").exists()
    assert (out / ".docs-curator/REPORT.md").exists()


def test_reason_chart_matches_the_reason_filter(pipeline):
    _, out, _ = pipeline
    page = page_of(out)
    chart = re.findall(r'<div class="bar-row"><code>(.*?)</code>.*?<span class="num">(\d+)</span>', page)
    options = re.findall("<option>(.*?)</option>", page.split('id="reason"')[1].split("</select>")[0])
    assert [r for r, _ in chart] == options
    assert sum(int(n) for _, n in chart) == len(decisions(out))
    assert f'<strong>Total</strong><span></span><span class="num">{len(decisions(out))}</span>' in page
