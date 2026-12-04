"""Unit tests for kg.py. Run: uv run --no-project --python 3.12 --with pytest --with pyyaml pytest docs/knowledge-graph/tests"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import kg  # noqa: E402

DOCS_CURATOR = HERE.parents[1] / "docs-curator"


def sh(cwd, *cmd):
    subprocess.run(cmd, cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def env(tmp_path, monkeypatch):
    repo = tmp_path / "proj"
    repo.mkdir()
    sh(repo, "git", "init", "-q", "-b", "develop")
    sh(repo, "git", "config", "user.email", "t@example.com")
    sh(repo, "git", "config", "user.name", "t")
    (repo / "docs").mkdir()
    (repo / "docs/a.md").write_text("# A\n")
    (repo / "docs/b.md").write_text("# B\n")
    (repo / "tests").mkdir()
    (repo / "tests/fixture.json").write_text("{}")
    (repo / ".gitignore").write_text("out/\n")
    sh(repo, "git", "add", ".")
    sh(repo, "git", "commit", "-qm", "init")
    (repo / "out/phi").mkdir(parents=True)
    (repo / "out/phi/app.md").write_text("patient\n")
    (repo / "out/build.md").write_text("build\n")
    root = tmp_path / "curated"
    monkeypatch.setenv("KG_CURATED_ROOT", str(root))
    monkeypatch.setenv("KG_SKILL_DOCS_CURATOR", str(DOCS_CURATOR))
    kg.cmd_init(argparse.Namespace(path=str(repo), codegraph=False))
    out = root / "proj"
    cfg = (out / "kg.yaml").read_text().replace("phi_globs: []", 'phi_globs: ["out/phi/*"]')
    (out / "kg.yaml").write_text(cfg)
    return argparse.Namespace(repo=repo, out=out, ctx=lambda: kg.Ctx(str(repo)))


# ----------------------------------------------------------------------------- gating


@pytest.mark.parametrize("branch,ok", [("develop", True), ("main", True), ("develop-adc", True),
                                       ("feature/x", False), ("developer", False)])
def test_gate_branches(env, branch, ok):
    sh(env.repo, "git", "checkout", "-qb", branch) if branch != "develop" else None
    ctx = env.ctx()
    assert kg.gate_state(ctx)["ok"] is ok
    if not ok:
        with pytest.raises(SystemExit) as e:
            kg.gate(ctx, argparse.Namespace(allow_any_branch=False), "curate")
        assert e.value.code == kg.EXIT_GATE


def test_gate_dirty_and_override(env):
    (env.repo / "docs/new.md").write_text("x")
    ctx = env.ctx()
    with pytest.raises(SystemExit) as e:
        kg.gate(ctx, argparse.Namespace(allow_any_branch=False), "apply")
    assert e.value.code == kg.EXIT_GATE
    kg.gate(ctx, argparse.Namespace(allow_any_branch=True), "apply")
    log = (env.out / ".kg/runs.jsonl").read_text()
    assert "gate_override" in log


# ----------------------------------------------------------------------------- overrides


def test_overrides_rules(env):
    (env.out / "overrides.manual.yaml").write_text(
        'overrides:\n  - path: "out/build.md"\n    action: include\n    note: "hand"\n')
    ctx = env.ctx()
    entries, stats = kg.build_overrides(ctx, kg.curate_module())
    assert entries["out/phi/app.md"] == ("exclude", "PHI (kg.yaml phi_globs)")
    assert entries["tests/fixture.json"][1] == "test fixture"
    assert entries["out/build.md"] == ("include", "hand")
    assert "docs/a.md" not in entries
    assert stats["walked"] == 5  # a.md b.md fixture.json phi/app.md build.md (.gitignore is unsupported)


def test_manual_include_of_phi_dies(env):
    (env.out / "overrides.manual.yaml").write_text(
        'overrides:\n  - path: "out/phi/app.md"\n    action: include\n')
    with pytest.raises(SystemExit):
        kg.build_overrides(env.ctx(), kg.curate_module())


def test_curate_module_missing_attr(env, tmp_path, monkeypatch):
    fake = tmp_path / "dc/scripts"
    fake.mkdir(parents=True)
    (fake / "curate.py").write_text("SUPPORTED = set()\n")
    monkeypatch.setenv("KG_SKILL_DOCS_CURATOR", str(tmp_path / "dc"))
    with pytest.raises(SystemExit):
        kg.curate_module()


# ----------------------------------------------------------------------------- PHI


def write_analysis(ctx, files, clusters=()):
    kg.write_json(ctx.work / "analysis.json", {"files": [{"path": p, "sha256": s} for p, s in files],
                                               "clusters": [{"id": i, "members": m} for i, m in clusters]})


def test_phi_purge_keeps_shared_sha(env):
    ctx = env.ctx()
    write_analysis(ctx, [("out/phi/a.pdf", "s1"), ("out/phi/b.pdf", "s2"), ("docs/b.pdf", "s2")])
    t = ctx.work / "text/v2"
    t.mkdir(parents=True)
    for s in ("s1", "s2"):
        (t / f"{s}.md").write_text("x")
    assert kg.phi_scan(ctx, ("cache",)) == [f"text cache: {t / 's1.md'}"]
    assert kg.purge_phi(ctx) == 1
    assert not (t / "s1.md").exists() and (t / "s2.md").exists()
    assert kg.phi_scan(ctx) == []


def test_phi_in_staging_and_graph_stops(env):
    ctx = env.ctx()
    (env.out / "staging/out/phi").mkdir(parents=True)
    (env.out / "staging/out/phi/app.md.md").write_text("x")
    kg.write_json(env.out / "graphify-out/graph.json",
                  {"nodes": [{"id": "n", "source_file": "out/phi/app.md.md"}], "links": []})
    hits = kg.phi_scan(ctx)
    assert any(h.startswith("staging") for h in hits) and any(h.startswith("graph.json") for h in hits)
    with pytest.raises(SystemExit) as e:
        kg.phi_gate(ctx, ("staging", "graph"), "graph prepare")
    assert e.value.code == kg.EXIT_PHI


# ----------------------------------------------------------------------------- verdicts


def setup_clusters(ctx, old_members, new_members, verdict, new_id="new1", old_id="old1", moves=()):
    files = {m: f"sha-{m}" for m in old_members}
    write_analysis(ctx, list(files.items()), [(old_id, old_members)])
    kg.register_analysis(ctx, kg.read_json(ctx.work / "analysis.json"))
    cur = {m: f"sha-{m}" for m in new_members}
    for old, new in moves:
        cur[new] = f"sha-{old}"
    write_analysis(ctx, list(cur.items()), [(new_id, new_members)])
    kg.write_json(ctx.work / f"work/verdicts/{old_id}.json", verdict)
    kg.write_json(ctx.work / f"work/queue/{new_id}.json", {"cluster_id": new_id})
    return kg.read_json(ctx.work / "analysis.json")


VERDICT = {"cluster_id": "old1", "reviewed": True,
           "revisions": [{"superseded": "d/m1", "superseded_by": "d/m2", "confidence": 0.9}],
           "conflicts": [{"topic": "t", "statements": [{"path": "d/m3", "quote": "a"}, {"path": "d/m4", "quote": "b"}]}]}


def test_carry_forward_above_threshold(env):
    ctx = env.ctx()
    old = [f"d/m{i}" for i in range(1, 10)]
    new = old + ["d/new"]  # 9/10 = 0.9
    an = setup_clusters(ctx, old, new, VERDICT)
    res = kg.carry_forward(ctx, an)
    assert [c["cluster"] for c in res["carried"]] == ["new1"]
    v = kg.read_json(ctx.work / "work/verdicts/new1.json")
    assert v["cluster_id"] == "new1" and v["revisions"] and v["conflicts"]
    assert v["carried_forward"]["new_members"] == ["d/new"] and v["carried_forward"]["review_done"] is False
    assert kg.archive_stale(ctx) == ["old1"]
    assert (ctx.work / "work/verdicts-stale/old1.json").exists()
    rs = kg.review_state(ctx)
    assert rs["needs_verdict"] == [] and rs["needs_recheck"][0]["cluster"] == "new1"


def test_carry_forward_below_threshold(env):
    ctx = env.ctx()
    old = [f"d/m{i}" for i in range(1, 5)]
    new = old[:3] + ["d/x", "d/y"]  # 3/6
    an = setup_clusters(ctx, old, new, VERDICT)
    res = kg.carry_forward(ctx, an)
    assert res["carried"] == [] and res["below_threshold"][0]["overlap"] == 0.5
    assert kg.review_state(ctx)["needs_verdict"] == ["new1"]


def test_carry_forward_follows_moves_and_drops_dead_claims(env):
    ctx = env.ctx()
    old = [f"d/m{i}" for i in range(1, 6)]
    new = ["d/m1", "d/m2", "d/m3", "e/m4", "d/m6"]  # m4 moved, m5 removed, m6 added -> 4/6
    an = setup_clusters(ctx, old, new, VERDICT, moves=[("d/m4", "e/m4")])
    (env.out / "kg.yaml").write_text((env.out / "kg.yaml").read_text().replace("verdict_overlap: 0.8", "verdict_overlap: 0.6"))
    ctx = env.ctx()
    res = kg.carry_forward(ctx, an)
    assert res["carried"]
    v = kg.read_json(ctx.work / "work/verdicts/new1.json")
    assert v["conflicts"][0]["statements"][1]["path"] == "e/m4"
    assert v["carried_forward"]["moved"] == {"d/m4": "e/m4"}


def test_restore_same_id_from_stale(env):
    ctx = env.ctx()
    write_analysis(ctx, [("a", "1")], [("c1", ["a"])])
    kg.write_json(ctx.work / "work/verdicts-stale/c1.json", {"cluster_id": "c1", "reviewed": True})
    kg.write_json(ctx.work / "work/queue/c1.json", {})
    res = kg.carry_forward(ctx, kg.read_json(ctx.work / "analysis.json"))
    assert res["restored"] == ["c1"] and (ctx.work / "work/verdicts/c1.json").exists()


# ----------------------------------------------------------------------------- graph


def graph(nodes):
    return {"nodes": [{"id": i, "source_file": f, "label": i, **({"community_name": c} if c else {})}
                      for i, f, c in nodes], "links": []}


def make_plan(ctx, changed, deleted=()):
    snap = kg.snapshot(ctx, "test")
    kg.write_json(ctx.kgdir / "graph-plan.json", {"snapshot": snap.name, "changed": list(changed), "deleted": list(deleted)})
    return snap


def test_graph_check(env):
    ctx = env.ctx()
    g = ctx.out / "graphify-out"
    kg.write_json(g / "graph.json", graph([("a1", "a.md", None), ("b1", "b.md", None), ("c1", "c.md", None)]))
    make_plan(ctx, changed=["a.md"], deleted=["c.md"])
    kg.write_json(g / ".graphify_extract.json", graph([("a2", "a.md", None), ("b2", "b.md", None)]))
    rc = kg.cmd_graph_check(argparse.Namespace(repo=str(env.repo), new=None))
    res = kg.read_json(ctx.kgdir / "graph-check.json")
    assert res["explained"] == 2 and [u["id"] for u in res["unexplained"]] == ["b1"] and rc == kg.EXIT_REVIEW
    kg.write_json(g / ".graphify_extract.json", graph([("a2", "a.md", None), ("b1", "b.md", None)]))
    assert kg.cmd_graph_check(argparse.Namespace(repo=str(env.repo), new=None)) == 0


def test_graph_labels(env):
    ctx = env.ctx()
    g = ctx.out / "graphify-out"
    kg.write_json(g / "graph.json", graph([("a", "x", "Alpha"), ("b", "x", "Alpha"), ("c", "x", "Beta"),
                                           ("d", "x", "Alpha"), ("e", "x", "Gamma"), ("f", "x", "Delta")]))
    make_plan(ctx, changed=[])
    kg.write_json(g / ".graphify_analysis.json", {"communities": {"0": ["a", "b", "c"], "1": ["d", "new"],
                                                                  "2": ["e", "f"], "3": ["new2"]}})
    kg.cmd_graph_labels(argparse.Namespace(repo=str(env.repo)))
    out = kg.read_json(ctx.kgdir / "labels-proposed.json")
    assert out["carried"]["0"] == "Alpha" and out["carried"]["1"] == "Alpha (2)"
    assert out["carried"]["2"] in ("Gamma", "Delta")  # 1 of 2 = 0.5 agreement
    assert "3" in out["needs_name"]


def test_cost_estimate():
    assert kg.avg_tokens_per_file({"runs": [{"input_tokens": 100, "files": 2}, {"input_tokens": 300, "files": 2}]}) == 100
    assert kg.avg_tokens_per_file({}) is None


# ----------------------------------------------------------------------------- snapshots / links


def test_snapshot_retention_and_restore(env, monkeypatch):
    ctx = env.ctx()
    g = ctx.out / "graphify-out/graph.json"
    names = []
    for i in range(5):
        kg.write_json(g, {"v": i})
        monkeypatch.setattr(kg, "now_ts", lambda i=i: f"2026010{i}T000000")
        names.append(kg.snapshot(ctx, f"s{i}").name)
    assert [s.name for s in kg.snapshots(ctx)] == names[-3:]
    kg.write_json(g, {"v": 99})
    kg.cmd_restore(argparse.Namespace(repo=str(env.repo), timestamp=names[2], only=None, yes=True))
    assert kg.read_json(g) == {"v": 2}


def test_links_home_form(env):
    ctx = env.ctx()
    (ctx.out / "graphify-out").mkdir(exist_ok=True)
    msg = kg.place_link(ctx.repo / "graphify-out", ctx.out / "graphify-out")
    assert msg.startswith("created")
    assert kg.place_link(ctx.repo / "graphify-out", ctx.out / "graphify-out").startswith("ok")
    (ctx.repo / "x").mkdir()
    with pytest.raises(SystemExit):
        kg.place_link(ctx.repo / "x", ctx.out / "graphify-out")


def test_config_validation(env):
    (env.out / "kg.yaml").write_text((env.out / "kg.yaml").read_text() + "\nbogus: 1\n")
    with pytest.raises(SystemExit):
        env.ctx()


def test_keeper_problems(env):
    ctx = env.ctx()
    rows = [{"run_id": "r1", "path": "docs/a.md", "action": "exclude", "reason": "exact_duplicate", "kept_instead": "out/build.md"},
            {"run_id": "r1", "path": "out/build.md", "action": "exclude", "reason": "override_exclude", "kept_instead": None},
            {"run_id": "r0", "path": "old", "action": "exclude", "kept_instead": "out/build.md"},
            # chain that ends in a staged revision: fine
            {"run_id": "r1", "path": "f/dup.pdf", "action": "exclude", "reason": "exact_duplicate", "kept_instead": "f/v1.pdf"},
            {"run_id": "r1", "path": "f/v1.pdf", "action": "exclude", "reason": "superseded", "kept_instead": "f/v2.pdf"},
            {"run_id": "r1", "path": "f/v2.pdf", "action": "include", "kept_instead": None},
            # keeper excluded, but the same bytes are staged under another path (an include override): fine
            {"run_id": "r1", "path": "g/copy.pdf", "action": "exclude", "reason": "exact_duplicate", "kept_instead": "out/build.md", "sha256": "S"},
            {"run_id": "r1", "path": "g/orig.pdf", "action": "include", "reason": "override_include", "kept_instead": None, "sha256": "S"}]
    (ctx.work).mkdir(parents=True, exist_ok=True)
    (ctx.work / "decisions.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    probs = kg.keeper_problems(ctx)
    assert [p["path"] for p in probs] == ["docs/a.md"] and probs[0]["chain_ends"] == "out/build.md"


def test_fix_manifest_anchor(env):
    ctx = env.ctx()
    (ctx.out / "staging/docs").mkdir(parents=True)
    (ctx.out / "staging/docs/a.md").write_text("x")
    kg.write_json(ctx.out / "graphify-out/manifest.json",
                  {"docs/a.md": {"h": 1}, "staging/docs/b.md": {"h": 2}, "gone.md": {"h": 3}})
    assert kg.fix_manifest_anchor(ctx) == 1
    m = kg.read_json(ctx.out / "graphify-out/manifest.json")
    assert set(m) == {"staging/docs/a.md", "staging/docs/b.md", "gone.md"}
    assert kg.fix_manifest_anchor(ctx) == 0


def test_phi_decisions_only_staged_actions(env):
    ctx = env.ctx()
    ctx.work.mkdir(parents=True, exist_ok=True)
    rows = [{"run_id": "r", "path": "out/phi/a.pdf", "action": "unreadable"},
            {"run_id": "r", "path": "out/phi/b.pdf", "action": "exclude"},
            {"run_id": "r", "path": "out/phi/c.pdf", "action": "convert"}]
    (ctx.work / "decisions.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    assert kg.phi_scan(ctx, ("staging",)) == ["decisions.jsonl: out/phi/c.pdf is convert"]


def test_auto_close(env):
    ctx = env.ctx()
    write_analysis(ctx, [("docs/a.md", "1"), ("out/build.md", "2"), ("docs/b.md", "3")],
                   [("c1", ["docs/a.md", "out/build.md"]), ("c2", ["docs/a.md", "docs/b.md"])])
    (ctx.out / "overrides.yaml").write_text('overrides:\n  - path: "out/build.md"\n    action: exclude\n')
    for c in ("c1", "c2"):
        kg.write_json(ctx.work / f"work/queue/{c}.json", {})
    assert kg.auto_close(ctx, kg.read_json(ctx.work / "analysis.json")) == ["c1"]
    assert kg.read_json(ctx.work / "work/verdicts/c1.json")["kg_auto"]
    assert kg.review_state(ctx)["needs_verdict"] == ["c2"]


def test_auto_close_reopens_after_include(env):
    ctx = env.ctx()
    write_analysis(ctx, [("docs/a.md", "1"), ("out/build.md", "2")], [("c1", ["docs/a.md", "out/build.md"])])
    kg.write_json(ctx.work / "work/queue/c1.json", {})
    (ctx.out / "overrides.yaml").write_text('overrides:\n  - path: "out/build.md"\n    action: exclude\n')
    an = kg.read_json(ctx.work / "analysis.json")
    assert kg.auto_close(ctx, an) == ["c1"]
    # the rules change: out/build.md is now included, so the cluster needs a real review again
    (ctx.out / "overrides.yaml").write_text('overrides:\n  - path: "out/build.md"\n    action: include\n')
    assert kg.reopen_auto(ctx, an) == ["c1"]
    assert kg.review_state(ctx)["needs_verdict"] == ["c1"]
    # a hand-written verdict is never reopened
    kg.write_json(ctx.work / "work/verdicts/c1.json", {"cluster_id": "c1", "reviewed": True})
    assert kg.reopen_auto(ctx, an) == []


def test_snapshot_dedup_and_pin(env, monkeypatch):
    ctx = env.ctx()
    g = ctx.out / "graphify-out/graph.json"
    kg.write_json(g, {"v": "good"})
    monkeypatch.setattr(kg, "now_ts", lambda: "20260101T000000")
    good = kg.snapshot(ctx, "before graph")
    assert kg.snapshot(ctx, "retry").name == good.name  # unchanged state: no new snapshot
    kg.write_json(ctx.kgdir / "graph-plan.json", {"snapshot": good.name, "changed": [], "deleted": []})
    for i in range(5):  # failed retries, each with a different broken graph
        kg.write_json(g, {"v": f"broken{i}"})
        monkeypatch.setattr(kg, "now_ts", lambda i=i: f"2026010{i + 2}T000000")
        kg.snapshot(ctx, "before curate")
    names = [s.name for s in kg.snapshots(ctx)]
    assert good.name in names and len(names) == 4  # newest 3 plus the pinned pre-run snapshot


def test_snapshot_keeps_decisions(env):
    ctx = env.ctx()
    ctx.work.mkdir(parents=True, exist_ok=True)
    (ctx.work / "decisions.jsonl").write_text('{"run_id": "r1", "path": "a", "action": "include"}\n')
    snap = kg.snapshot(ctx, "before curate")
    assert (snap / ".docs-curator/decisions.jsonl").read_text().startswith('{"run_id": "r1"')


def set_graph_excludes(env, pats):
    import yaml
    cfg = yaml.safe_load((env.out / "kg.yaml").read_text())
    cfg["graph"]["excludes"] = pats
    (env.out / "kg.yaml").write_text(yaml.safe_dump(cfg))
    return env.ctx()


def test_sync_graph_excludes(env):
    ctx = env.ctx()
    assert kg.sync_graph_excludes(ctx) is False  # unset: graphify's file left alone
    kg.write_json(ctx.out / "graphify-out/.graphify_build.json", {"excludes": ["old/a.md"], "gitignore": True})
    ctx = set_graph_excludes(env, ["*.xlsx.md", "!/docs/keep.xlsx.md"])
    assert kg.sync_graph_excludes(ctx) is True
    b = kg.read_json(ctx.out / "graphify-out/.graphify_build.json")
    assert b == {"excludes": ["*.xlsx.md", "!/docs/keep.xlsx.md"], "gitignore": True}
    assert kg.sync_graph_excludes(ctx) is False  # idempotent


def test_bad_graph_excludes_rejected(env):
    import yaml
    cfg = yaml.safe_load((env.out / "kg.yaml").read_text())
    cfg["graph"]["excludes"] = "*.xlsx.md"
    (env.out / "kg.yaml").write_text(yaml.safe_dump(cfg))
    with pytest.raises(SystemExit):
        env.ctx()


def test_newly_excluded_sources_and_check(env):
    ctx = env.ctx()
    st = ctx.out / "staging/docs"
    st.mkdir(parents=True)
    for f in ("a.md", "form.pdf.md"):
        (st / f).write_text("x\n")
    g = ctx.out / "graphify-out"
    kg.write_json(g / "graph.json", graph([("a1", "docs/a.md", None), ("f1", "docs/form.pdf.md", None),
                                           ("gone", "docs/deleted.md", None)]))
    # form.pdf.md still exists but is no longer scanned; deleted.md is gone and never in the manifest
    assert kg.newly_excluded_sources(ctx, ["docs/a.md"]) == ["docs/deleted.md", "docs/form.pdf.md"]
    snap = kg.snapshot(ctx, "before graph")
    kg.write_json(ctx.kgdir / "graph-plan.json", {"snapshot": snap.name, "changed": [], "deleted": ["docs/deleted.md"],
                                                  "excluded": ["docs/form.pdf.md"]})
    kg.write_json(g / ".graphify_extract.json", graph([("a1", "docs/a.md", None)]))
    assert kg.cmd_graph_check(argparse.Namespace(repo=str(env.repo), new=None)) == 0
    assert kg.read_json(ctx.kgdir / "graph-check.json")["explained"] == 2


def test_run_curate_passes_no_extract(env, monkeypatch):
    ctx = env.ctx()
    seen = []
    monkeypatch.setattr(kg, "run", lambda cmd, **kw: seen.append([str(c) for c in cmd]))
    kg.run_curate(ctx, "update")
    assert seen[-1][-2:] == ["--no-extract", "out/phi/*"]  # this checkout of docs-curator supports it
    kg.run_curate(ctx, "apply")
    assert "--no-extract" not in seen[-1]


def test_carry_forward_subset_below_threshold(env):
    ctx = env.ctx()
    old = [f"d/m{i}" for i in range(1, 9)]
    new = old[:3]  # 3/8 overlap, but nothing was added: the old verdict covers every member
    an = setup_clusters(ctx, old, new, VERDICT)
    res = kg.carry_forward(ctx, an)
    assert [c["cluster"] for c in res["carried"]] == ["new1"] and not res["below_threshold"]
    v = kg.read_json(ctx.work / "work/verdicts/new1.json")
    assert v["carried_forward"]["review_done"] is True and v["carried_forward"]["new_members"] == []
    assert v["revisions"] and v["conflicts"] == []  # the m3/m4 conflict lost m4, so it is dropped
    assert kg.review_state(ctx)["needs_verdict"] == []


def test_mapper_gets_only_allowlisted_env(env, monkeypatch):
    (env.out / "map.py").write_text(
        "import json, os\nfrom pathlib import Path\n"
        "Path(os.environ['KG_OUT'], 'env.json').write_text(json.dumps(dict(os.environ)))\n")
    monkeypatch.setenv("SOME_API_KEY", "secret")
    monkeypatch.setenv("LC_TIME", "C")
    kg.run_mapper(env.ctx(), {"name": "other", "path": str(env.repo), "mapper": "map.py"})
    seen = kg.read_json(env.out / "env.json")
    assert "SOME_API_KEY" not in seen and "KG_CURATED_ROOT" not in seen
    assert seen["LC_TIME"] == "C" and seen["PATH"] and seen["HOME"]
    assert seen["KG_SOURCE"] == str(env.ctx().repo) and seen["KG_RELATED_NAME"] == "other"
    assert seen["KG_RELATED_PATH"] == str(env.repo) and seen["KG_OUT"] == str(env.ctx().out)


def test_readme_example_kg_yaml_is_valid():
    import re
    import yaml
    md = (HERE.parent / "README.md").read_text(encoding="utf-8")
    block = re.search(r"## Example kg.yaml.*?```yaml\n(.*?)```", md, re.S).group(1)
    cfg = kg.validate_config(yaml.safe_load(block), "README example")
    assert cfg["graph"]["excludes"] and cfg["related_repos"][0]["name"]


def test_subset_carry_limited_to_small_fully_read(env):
    ctx = env.ctx()
    big = [f"d/m{i}" for i in range(1, 31)]  # 30 members > subset_max_members (25)
    an = setup_clusters(ctx, big, big[:3], VERDICT)
    assert kg.carry_forward(ctx, an)["carried"] == []
    assert kg.review_state(ctx)["needs_verdict"] == ["new1"]


def test_subset_carry_skips_partial_read(env):
    ctx = env.ctx()
    old = [f"d/m{i}" for i in range(1, 9)]
    an = setup_clusters(ctx, old, old[:3], {**VERDICT, "partial_read": True})
    assert kg.carry_forward(ctx, an)["carried"] == []


def test_restamp_newline_only(env):
    import hashlib
    ctx = env.ctx()
    st = ctx.out / "staging/docs"
    st.mkdir(parents=True)
    (st / "same.md").write_text("body\n")      # old content was "body"
    (st / "edited.md").write_text("new body\n")  # old content was "body" too, but text changed
    old = hashlib.md5(b"body").hexdigest()
    kg.write_json(ctx.out / "graphify-out/manifest.json", {
        "staging/docs/same.md": {"mtime": 1, "ast_hash": old, "semantic_hash": old},
        "staging/docs/edited.md": {"mtime": 1, "ast_hash": old, "semantic_hash": old}})
    assert kg.restamp_newline_only(ctx) == ["docs/same.md"]
    m = kg.read_json(ctx.out / "graphify-out/manifest.json")
    assert m["staging/docs/same.md"]["semantic_hash"] == hashlib.md5(b"body\n").hexdigest()
    assert m["staging/docs/edited.md"]["semantic_hash"] == old  # a real change still re-extracts
    assert kg.restamp_newline_only(ctx) == []


def test_graph_labels_unique_with_existing_suffixes(env):
    ctx = env.ctx()
    g = ctx.out / "graphify-out"
    kg.write_json(g / "graph.json", graph([("a", "x", "Epic G"), ("b", "x", "Epic G"), ("c", "x", "Epic G (2)"),
                                           ("d", "x", "Epic G (2)"), ("e", "x", "Epic G")]))
    make_plan(ctx, changed=[])
    kg.write_json(g / ".graphify_analysis.json", {"communities": {"0": ["a", "b"], "1": ["c", "d"], "2": ["e"]}})
    kg.cmd_graph_labels(argparse.Namespace(repo=str(env.repo)))
    carried = kg.read_json(ctx.kgdir / "labels-proposed.json")["carried"]
    assert sorted(carried.values()) == ["Epic G", "Epic G (2)", "Epic G (3)"]


def test_graph_labels_mostly_new_community_gets_fresh_name(env):
    ctx = env.ctx()
    g = ctx.out / "graphify-out"
    kg.write_json(g / "graph.json", graph([("a", "x", "Epic G"), ("b", "x", "Epic G")]))
    make_plan(ctx, changed=[])
    # 2 old nodes named "Epic G" + 8 new contract nodes: unanimous among the labelled, but 80% unknown
    kg.write_json(g / ".graphify_analysis.json", {"communities": {"0": ["a", "b"] + [f"api{i}" for i in range(8)]}})
    kg.cmd_graph_labels(argparse.Namespace(repo=str(env.repo)))
    out = kg.read_json(ctx.kgdir / "labels-proposed.json")
    assert out["carried"] == {} and "0" in out["needs_name"]


def test_prepare_prunes_phi_already_in_graph(env, monkeypatch):
    ctx = env.ctx()
    st = ctx.out / "staging/docs"
    st.mkdir(parents=True)
    (st / "a.md").write_text("x\n")
    g = ctx.out / "graphify-out"
    kg.write_json(g / "graph.json", graph([("a1", "docs/a.md", None), ("p1", "out/phi/app.md", None)]))
    (ctx.repo / "graphify-out").symlink_to(g, target_is_directory=True)

    def fake_run(cmd, **kw):  # graphify detection: only docs/a.md is scanned
        return argparse.Namespace(stdout=json.dumps({"new_files": {}, "deleted": [], "files": [str(st / "a.md")],
                                                     "total_files": 1, "new_total": 0}))
    monkeypatch.setattr(kg, "run", fake_run)
    monkeypatch.setattr(kg, "graphify_python", lambda ctx: "python")
    assert kg.cmd_graph_prepare(argparse.Namespace(repo=str(env.repo), allow_any_branch=True)) == 0
    plan = kg.read_json(ctx.kgdir / "graph-plan.json")
    assert plan["phi_pruned"] == ["out/phi/app.md"] and "out/phi/app.md" in plan["excluded"]
    assert len(plan["prune_sources"]) == len(set(plan["prune_sources"]))  # no file listed twice
    with pytest.raises(SystemExit) as e:  # finish refuses while the PHI node is still in the graph
        kg.cmd_graph_finish(argparse.Namespace(repo=str(env.repo)))
    assert e.value.code == kg.EXIT_PHI


def test_prepare_phi_in_graph_already_deleted(env, monkeypatch):
    ctx = env.ctx()
    st = ctx.out / "staging/docs"
    st.mkdir(parents=True)
    (st / "a.md").write_text("x\n")
    g = ctx.out / "graphify-out"
    kg.write_json(g / "graph.json", graph([("a1", "docs/a.md", None), ("p1", "out/phi/app.md", None)]))
    (ctx.repo / "graphify-out").symlink_to(g, target_is_directory=True)
    phi_abs = str(ctx.out / "staging/out/phi/app.md")

    def fake_run(cmd, **kw):  # graphify itself reports the PHI file as deleted
        return argparse.Namespace(stdout=json.dumps({"new_files": {}, "deleted": [phi_abs], "files": [str(st / "a.md")],
                                                     "total_files": 1, "new_total": 0}))
    monkeypatch.setattr(kg, "run", fake_run)
    monkeypatch.setattr(kg, "graphify_python", lambda ctx: "python")
    assert kg.cmd_graph_prepare(argparse.Namespace(repo=str(env.repo), allow_any_branch=True)) == 0
    plan = kg.read_json(ctx.kgdir / "graph-plan.json")
    assert plan["deleted"] == ["out/phi/app.md"] and plan["excluded"] == [] and plan["prune_sources"] == [phi_abs]


def test_finish_records_files_still_queued(env):
    import hashlib
    ctx = env.ctx()
    st = ctx.out / "staging/docs"
    st.mkdir(parents=True)
    (st / "done.md").write_text("done\n")
    (st / "queued.md").write_text("queued\n")
    kg.write_json(ctx.out / "graphify-out/graph.json", graph([("a", "docs/done.md", None)]))
    kg.write_json(ctx.out / "graphify-out/manifest.json", {
        "staging/docs/done.md": {"semantic_hash": hashlib.md5(b"done\n").hexdigest()},
        "staging/docs/queued.md": {"semantic_hash": "old"}})
    kg.write_json(ctx.kgdir / "graph-plan.json", {"snapshot": "x", "changed": ["docs/done.md", "docs/queued.md"]})
    kg.write_json(ctx.kgdir / "state.json", {"curated_head": kg.git(ctx.repo, "rev-parse", "HEAD")})
    kg.cmd_graph_finish(argparse.Namespace(repo=str(env.repo)))
    assert kg.read_json(ctx.kgdir / "state.json")["graph_pending"] == ["docs/queued.md"]


def test_next_step_reports_queued_files(env, monkeypatch):
    ctx = env.ctx()
    head = kg.git(ctx.repo, "rev-parse", "HEAD")
    ctx.work.mkdir(parents=True, exist_ok=True)
    kg.write_json(ctx.work / "analysis.json", {"files": [], "clusters": []})
    (ctx.work / "decisions.jsonl").write_text("")
    (ctx.out / "staging").mkdir(exist_ok=True)
    kg.write_json(ctx.kgdir / "state.json", {"curated_head": head, "graphed_head": head})
    assert kg.next_step(ctx) == ("none", "up to date")
    kg.write_json(ctx.kgdir / "state.json", {"curated_head": head, "graphed_head": head, "graph_pending": ["docs/q.md"]})
    who, what = kg.next_step(ctx)
    assert who == "kg" and what.startswith("graph prepare") and "1 changed file(s) still queued" in what


def staged_and_curated(ctx):
    head = kg.git(ctx.repo, "rev-parse", "HEAD")
    ctx.work.mkdir(parents=True, exist_ok=True)
    kg.write_json(ctx.work / "analysis.json", {"files": [], "clusters": []})
    (ctx.work / "decisions.jsonl").write_text("")
    (ctx.out / "staging").mkdir(exist_ok=True)
    kg.write_json(ctx.kgdir / "state.json", {"curated_head": head})


def test_graph_refresh_on_request_stops_after_apply(env):
    ctx = env.ctx()
    staged_and_curated(ctx)
    assert kg.next_step(ctx) == ("kg", "graph prepare")  # default: always
    cfg = (env.out / "kg.yaml").read_text().replace("refresh: always", "refresh: on_request")
    (env.out / "kg.yaml").write_text(cfg)
    ctx = env.ctx()
    who, what = kg.next_step(ctx)
    assert who == "none" and "on request" in what
    st = kg.read_json(ctx.kgdir / "state.json")
    kg.write_json(ctx.kgdir / "state.json", {**st, "graphed_head": st["curated_head"], "graph_pending": ["docs/q.md"]})
    assert kg.next_step(ctx)[0] == "none"
    kg.write_json(ctx.kgdir / "graph-plan.json", {"snapshot": "x"})  # an asked-for run in progress still shows
    assert kg.next_step(ctx)[0] == "skill"


def test_all_on_request_syncs_code_graph(env, monkeypatch):
    ctx = env.ctx()
    staged_and_curated(ctx)
    (env.out / "kg.yaml").write_text((env.out / "kg.yaml").read_text().replace("refresh: always", "refresh: on_request"))
    (env.repo / ".codegraph").mkdir()
    calls = []
    monkeypatch.setattr(kg, "cmd_preflight", lambda a: 0)
    monkeypatch.setattr(kg, "cmd_code", lambda a: calls.append("code") or 0)
    rc = kg.cmd_all(argparse.Namespace(repo=str(env.repo), dry_run=False, allow_any_branch=False))
    assert rc == 0 and calls == ["code"]


def test_graph_refresh_rejects_unknown_value(env):
    (env.out / "kg.yaml").write_text((env.out / "kg.yaml").read_text().replace("refresh: always", "refresh: weekly"))
    with pytest.raises(SystemExit):
        env.ctx()


def test_estimate_counts_long_files(env, monkeypatch):
    ctx = env.ctx()
    st = ctx.out / "staging/docs"
    st.mkdir(parents=True)
    (st / "long.json.md").write_text("x\n" * 2500)
    for i in range(3):
        (st / f"small{i}.md").write_text("x\n")
    g = ctx.out / "graphify-out"
    kg.write_json(g / "graph.json", graph([("a", "docs/small0.md", None)]))
    kg.write_json(g / "cost.json", {"runs": [{"input_tokens": 1000, "files": 1}]})
    (ctx.repo / "graphify-out").symlink_to(g, target_is_directory=True)
    files = [str(st / f) for f in ("long.json.md", "small0.md", "small1.md", "small2.md")]
    monkeypatch.setattr(kg, "run", lambda cmd, **kw: argparse.Namespace(stdout=json.dumps(
        {"new_files": {"document": files}, "deleted": [], "files": files, "total_files": 4, "new_total": 4})))
    monkeypatch.setattr(kg, "graphify_python", lambda ctx: "python")
    kg.cmd_graph_prepare(argparse.Namespace(repo=str(env.repo), allow_any_branch=True))
    plan = kg.read_json(ctx.kgdir / "graph-plan.json")
    assert plan["long_files"] == ["docs/long.json.md"] and plan["estimated_chunks"] == 2  # 3 small + 1 long


def test_apply_fixups_merge_link_selfloop_idempotent():
    g = {"nodes": [{"id": "a"}, {"id": "a_dup"}, {"id": "b"}, {"id": "c"}],
         "links": [{"source": "a_dup", "target": "b", "relation": "references"},
                   {"source": "a", "target": "b", "relation": "references"},
                   {"source": "a", "target": "a_dup", "relation": "semantically_similar_to"},
                   {"source": "c", "target": "c", "relation": "references"}],
         "hyperedges": [{"id": "h", "nodes": ["a", "a_dup", "b"]}]}
    fx = {"merge": [{"drop": "a_dup", "into": "a"}], "links": [{"source": "c", "target": "b", "relation": "calls"},
                                                              {"source": "c", "target": "missing"}]}
    st = kg.apply_fixups(g, fx)
    assert st["merged"] == 1 and st["linked"] == 1 and st["self_loops"] == 2 and st["dup_edges"] == 1
    assert {n["id"] for n in g["nodes"]} == {"a", "b", "c"} and next(n for n in g["nodes"] if n["id"] == "a")["aliases"] == ["a_dup"]
    assert sorted((e["source"], e["target"], e["relation"]) for e in g["links"]) == [("a", "b", "references"), ("c", "b", "calls")]
    assert g["hyperedges"][0]["nodes"] == ["a", "b"] and st["link_skipped"] == ["c -> missing"]
    st2 = kg.apply_fixups(g, fx)  # second run changes nothing
    assert st2["merged"] == st2["linked"] == st2["self_loops"] == st2["dup_edges"] == 0


def test_graph_fixups_command_and_finish(env):
    ctx = env.ctx()
    (ctx.out / "graph-fixups.yaml").write_text("merge:\n  - {drop: x2, into: x1}\n")
    g = ctx.out / "graphify-out"
    kg.write_json(g / "graph.json", {"nodes": [{"id": "x1", "source_file": "d/a.md"}, {"id": "x2", "source_file": "d/b.md"}], "links": []})
    kg.cmd_graph_finish(argparse.Namespace(repo=str(env.repo)))  # finish applies fixups it finds unapplied
    assert [n["id"] for n in kg.read_json(g / "graph.json")["nodes"]] == ["x1"]
    (ctx.out / "graph-fixups.yaml").write_text("bogus: 1\n")
    with pytest.raises(SystemExit):
        kg.load_fixups(ctx)


def test_graph_check_counts_fixup_merges_as_explained(env):
    ctx = env.ctx()
    g = ctx.out / "graphify-out"
    kg.write_json(g / "graph.json", graph([("a", "x.md", None), ("a_dup", "y.md", None)]))
    make_plan(ctx, changed=[])
    (ctx.out / "graph-fixups.yaml").write_text("merge:\n  - {drop: a_dup, into: a}\n")
    kg.write_json(g / ".graphify_extract.json", graph([("a", "x.md", None)]))
    assert kg.cmd_graph_check(argparse.Namespace(repo=str(env.repo), new=None)) == 0


def test_apply_fixups_keeps_one_edge_per_pair():
    g = {"directed": False, "nodes": [{"id": "a"}, {"id": "a2"}, {"id": "b"}],
         "links": [{"source": "a", "target": "b", "relation": "references", "confidence_score": 0.75},
                   {"source": "b", "target": "a2", "relation": "shares_data_with", "confidence_score": 0.95}]}
    st = kg.apply_fixups(g, {"merge": [{"drop": "a2", "into": "a"}], "links": []})
    assert st["dup_edges"] == 1 and len(g["links"]) == 1 and g["links"][0]["relation"] == "shares_data_with"


# ----------------------------------------------------------------------------- classifier batches


def queue_batch(ctx, batch="b1", docs=2):
    kg.write_json(ctx.work / f"work/classify/queue/{batch}.json",
                  {"batch_id": batch, "model": "haiku", "docs": [{"path": f"docs/{i}.md"} for i in range(docs)]})


def test_classify_state_and_review_state(env):
    ctx = env.ctx()
    assert kg.classify_state(ctx) == ([], [])
    queue_batch(ctx, "b1")
    queue_batch(ctx, "b2")
    kg.write_json(ctx.work / "work/queue/c1.json", {})
    kg.write_json(ctx.work / "work/classify/labels/b2.json", {"batch_id": "b2", "labels": []})
    assert kg.classify_state(ctx) == (["b1"], ["b2"])
    rs = kg.review_state(ctx)
    assert rs["needs_labels"] == ["b1"] and rs["labels_unapplied"] == ["b2"]
    assert rs["needs_verdict"] == []  # verdicts wait: typing will renumber the clusters


def test_next_step_labels_before_verdicts(env):
    ctx = env.ctx()
    head = kg.git(ctx.repo, "rev-parse", "HEAD")
    kg.write_json(ctx.work / "analysis.json", {"files": [], "clusters": []})
    kg.write_json(ctx.kgdir / "state.json", {"curated_head": head})
    kg.write_json(ctx.work / "work/queue/c1.json", {})
    assert kg.next_step(ctx) == ("skill", "review clusters (kg review)")
    queue_batch(ctx)
    assert kg.next_step(ctx) == ("skill", "label untyped documents (kg review)")
    kg.write_json(ctx.work / "work/classify/labels/b1.json", {"labels": []})
    assert kg.next_step(ctx) == ("kg", "curate")  # apply the labels


def test_apply_refuses_while_labels_are_missing(env):
    ctx = env.ctx()
    queue_batch(ctx)
    args = argparse.Namespace(repo=ctx.repo, allow_any_branch=False, allow_unreviewed=False, skip_related=True)
    with pytest.raises(SystemExit) as e:
        kg.cmd_apply(args, ctx)
    assert e.value.code == kg.EXIT_REVIEW


def test_curate_stops_for_labels_before_cluster_bookkeeping(env, monkeypatch, capsys):
    ctx = env.ctx()

    def fake_curate(c, *a):
        write_analysis(c, [("docs/a.md", "1"), ("docs/b.md", "2")], [("c1", ["docs/a.md", "docs/b.md"])])
        kg.write_json(c.work / "work/queue/c1.json", {})
        queue_batch(c)

    monkeypatch.setattr(kg, "run_curate", fake_curate)
    args = argparse.Namespace(repo=ctx.repo, allow_any_branch=False)
    assert kg.cmd_curate(args, ctx) == kg.EXIT_REVIEW
    out = capsys.readouterr().out
    assert "classifier batch(es) need labels" in out and "label: work/classify/queue/b1.json (2 document(s), model haiku)" in out
    assert not kg.registry_path(ctx).exists()  # the pre-typing clusters were not registered
    assert not (ctx.work / "work/verdicts").exists() or not any((ctx.work / "work/verdicts").iterdir())
    # labels arrive, the next curate re-analyzes and (with the queue rebuilt empty) carries on
    kg.write_json(ctx.work / "work/classify/labels/b1.json", {"labels": []})

    def fake_curate_again(c, *a):
        write_analysis(c, [("docs/a.md", "1"), ("docs/b.md", "2")], [("c2", ["docs/a.md", "docs/b.md"])])
        for f in list((c.work / "work/queue").glob("*.json")) + list((c.work / "work/classify/queue").glob("*.json")):
            f.unlink()  # analyze rebuilds both queues
        kg.write_json(c.work / "work/queue/c2.json", {})

    monkeypatch.setattr(kg, "run_curate", fake_curate_again)
    assert kg.cmd_curate(args, ctx) == kg.EXIT_REVIEW  # now a cluster needs a verdict
    assert "1 cluster(s) need a verdict" in capsys.readouterr().out


def test_labels_are_snapshotted():
    assert ("curator", ".docs-curator/work/classify/labels") in kg.SNAPSHOT_FILES


def test_escalation_blocks_until_the_deep_verdict_is_written(env):
    ctx = env.ctx()
    kg.write_json(ctx.work / "work/queue/c1.json", {"review": {"tier": "deep", "reasons": ["escalated_conflict_found"]}})
    kg.write_json(ctx.work / "work/verdicts/c1.json", {"cluster_id": "c1", "reviewed": True, "review_tier": "standard"})
    kg.write_json(ctx.work / "work/queue/c2.json", {"review": {"tier": "deep", "reasons": ["large_cluster"]}})
    kg.write_json(ctx.work / "work/verdicts/c2.json", {"cluster_id": "c2", "reviewed": True})
    rs = kg.review_state(ctx)
    assert rs["needs_escalation"] == [{"cluster": "c1", "reason": "conflict_found"}] and rs["needs_verdict"] == []
    kg.write_json(ctx.work / "work/verdicts/c1.json", {"cluster_id": "c1", "reviewed": True, "review_tier": "deep"})
    assert kg.review_state(ctx)["needs_escalation"] == []


# ----------------------------------------------------------------------------- needs and external repos


def ns(**kw):
    return argparse.Namespace(repo=kw.pop("repo", None), **kw)


def needs(env, ncmd, **kw):
    return kg.cmd_needs(ns(repo=str(env.repo), ncmd=ncmd, **kw))


@pytest.fixture
def ext(env, tmp_path):
    clone = tmp_path / "other"
    clone.mkdir()
    sh(clone, "git", "init", "-q", "-b", "main")
    sh(clone, "git", "config", "user.email", "t@example.com")
    sh(clone, "git", "config", "user.name", "t")
    (clone / "docs").mkdir()
    (clone / "docs/contract.md").write_text("# Payment contract\n\nSettlement within two days.\n")
    (clone / "docs/party.md").write_text("# Party\n\nOffice party notes.\n")
    (clone / "phi").mkdir()
    (clone / "phi/p.md").write_text("# Patient\n\nsecret\n")
    sh(clone, "git", "add", ".")
    sh(clone, "git", "commit", "-qm", "init")
    env.clone = clone
    needs(env, "init")
    needs(env, "add-goal", text="Settle payments correctly")
    needs(env, "approve-goals")
    needs(env, "add-question", text="What settlement window does the partner promise?", goal="g1", expects="contract")
    return env


def xcmd(env, xcmd, name="other", **kw):
    return kg.cmd_external(ns(repo=str(env.repo), xcmd=xcmd, name=name, **kw))


def test_needs_gate_requires_approved_goals_and_evidence(env):
    needs(env, "init")
    needs(env, "add-goal", text="g")
    with pytest.raises(SystemExit):  # goals not approved yet
        needs(env, "add-question", text="q?", goal="g1", expects=None)
    needs(env, "approve-goals")
    needs(env, "add-question", text="q?", goal="g1", expects=None)
    with pytest.raises(SystemExit):  # no evidence from the primary graph
        needs(env, "set", qid="q1", status="external-only", evidence=None, answer=None, source=None)
    with pytest.raises(SystemExit):  # cannot be answered externally before it is external-only
        needs(env, "set", qid="q1", status="answered-externally", evidence=None, answer="a", source="s")
    needs(env, "set", qid="q1", status="external-only", evidence="graphify query returned nothing", answer=None, source=None)
    needs(env, "set", qid="q1", status="answered-externally", evidence=None, answer="two days", source="docs/contract.md")
    q = kg.load_needs(env.ctx())["questions"][0]
    assert q["status"] == "answered-externally" and q["source"] == "docs/contract.md"


def test_external_add_requires_phi_decision_and_a_clone(ext, tmp_path):
    with pytest.raises(SystemExit):
        xcmd(ext, "add", path=str(ext.clone), phi_glob=None, no_phi=False)
    with pytest.raises(SystemExit):
        xcmd(ext, "add", path=str(tmp_path), phi_glob=["x"], no_phi=False)  # not a git clone
    xcmd(ext, "add", path=str(ext.clone), phi_glob=["phi/*"], no_phi=False)
    assert (ext.out / "external/other/external.yaml").exists()


def test_external_scope_phi_caps_and_widening(ext):
    needs(ext, "set", qid="q1", status="external-only", evidence="nothing found", answer=None, source=None)
    xcmd(ext, "add", path=str(ext.clone), phi_glob=["phi/*"], no_phi=False)
    xcmd(ext, "inventory")
    inv = json.loads((ext.out / "external/other/inventory.json").read_text())
    assert {f["path"] for f in inv["files"]} == {"docs/contract.md", "docs/party.md"}  # PHI never listed
    scope = ext.out / "external/other/scope.yaml"

    def do_scope(text, **kw):
        scope.write_text(text)
        return xcmd(ext, "scope", approve=kw.get("approve", False), accept_over_cap=kw.get("over", False))

    with pytest.raises(SystemExit) as e:  # PHI path named in scope
        do_scope("files:\n  - path: phi/p.md\n    questions: [q1]\n")
    assert e.value.code == kg.EXIT_PHI
    with pytest.raises(SystemExit):  # a file with no question
        do_scope("files:\n  - docs/contract.md\n")
    with pytest.raises(SystemExit):  # unknown question
        do_scope("files:\n  - path: docs/contract.md\n    questions: [q9]\n")

    cfg = (ext.out / "kg.yaml").read_text().replace("max_files: 50", "max_files: 1")
    (ext.out / "kg.yaml").write_text(cfg)
    with pytest.raises(SystemExit) as e:  # two files over a one-file cap needs a separate yes
        do_scope("files:\n  - path: docs/*.md\n    questions: [q1]\n", approve=True)
    assert e.value.code == kg.EXIT_REVIEW
    do_scope("files:\n  - path: docs/contract.md\n    questions: [q1]\n", approve=True)  # first approval: not a widening

    for x in "abc":
        (ext.clone / f"docs/{x}.md").write_text(f"# {x}\n")
    xcmd(ext, "inventory")

    def widened(letters):
        body = "files:\n  - path: docs/contract.md\n    questions: [q1]\n" + "".join(
            f"  - path: docs/{x}.md\n    questions: [q1]\n" for x in letters)
        do_scope(body, approve=True, over=True)

    widened("a")
    widened("ab")
    assert kg.load_needs(ext.ctx())["questions"][0]["widen_rounds"] == 2
    with pytest.raises(SystemExit) as e:  # a third widening is refused
        widened("abc")
    assert e.value.code == kg.EXIT_REVIEW


def test_external_build_is_scoped_and_read_only(ext):
    needs(ext, "set", qid="q1", status="external-only", evidence="nothing found", answer=None, source=None)
    xcmd(ext, "add", path=str(ext.clone), phi_glob=["phi/*"], no_phi=False)
    xcmd(ext, "inventory")
    d = ext.out / "external/other"
    (d / "config.yaml").write_text("embedding_backend: tfidf\n")
    (d / "scope.yaml").write_text("files:\n  - path: docs/contract.md\n    questions: [q1]\n")
    with pytest.raises(SystemExit):  # not approved yet
        xcmd(ext, "build")
    xcmd(ext, "scope", approve=True, accept_over_cap=False)
    before = {p: p.read_bytes() for p in ext.clone.rglob("*") if p.is_file() and ".git" not in p.parts}
    xcmd(ext, "build")
    xcmd(ext, "apply")
    after = {p: p.read_bytes() for p in ext.clone.rglob("*") if p.is_file() and ".git" not in p.parts}
    assert before == after  # nothing written to the external clone, no symlinks either
    staged = {p.name for p in (d / "staging").rglob("*.md") if "_curated" not in p.parts}
    assert any("contract" in n for n in staged) and not any("party" in n for n in staged)
    assert not (ext.clone / "graphify-out").exists() and not (ext.clone / ".docs-curator").exists()
    (ext.clone / "docs/party.md").write_text("# Party\n\nchanged\n")
    sh(ext.clone, "git", "commit", "-qam", "party")
    xcmd(ext, "status")  # drift only outside scope: reported, no crash


def test_external_prune_drops_files_of_retired_questions(ext):
    needs(ext, "set", qid="q1", status="external-only", evidence="nothing", answer=None, source=None)
    xcmd(ext, "add", path=str(ext.clone), phi_glob=None, no_phi=True)
    xcmd(ext, "inventory")
    d = ext.out / "external/other"
    (d / "scope.yaml").write_text("files:\n  - path: docs/contract.md\n    questions: [q1]\n")
    xcmd(ext, "scope", approve=True, accept_over_cap=False)
    needs(ext, "set", qid="q1", status="retired", evidence=None, answer=None, source=None)
    xcmd(ext, "prune", yes=True)
    assert not (d / "scope.approved.json").exists()
    assert "contract.md" not in (d / "scope.yaml").read_text()


# ----------------------------------------------------------------------------- 2026-11-18 rebuild findings


def prepare_with(env, monkeypatch, files, deleted=(), cost=None, content=b"x\n"):
    ctx = env.ctx()
    st = ctx.out / "staging/docs"
    st.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in files:
        (st / name).write_bytes(content)
        paths.append(str(st / name))
    g = ctx.out / "graphify-out"
    kg.write_json(g / "graph.json", graph([("a", "docs/keep.md", None)]))
    if cost is not None:
        kg.write_json(g / "cost.json", cost)
    if not (ctx.repo / "graphify-out").is_symlink():
        (ctx.repo / "graphify-out").symlink_to(g, target_is_directory=True)
    monkeypatch.setattr(kg, "run", lambda cmd, **kw: argparse.Namespace(stdout=json.dumps(
        {"new_files": {"document": paths} if paths else {}, "deleted": list(deleted), "files": paths,
         "total_files": len(paths), "new_total": len(paths)})))
    monkeypatch.setattr(kg, "graphify_python", lambda ctx: "python")
    kg.cmd_graph_prepare(argparse.Namespace(repo=str(env.repo), allow_any_branch=True))
    return ctx, kg.read_json(ctx.kgdir / "graph-plan.json")


def test_estimate_without_cost_history_counts_file_content(env, monkeypatch):
    # bug 1: after a wipe there is no cost.json; the estimate must still price the files themselves
    ctx, plan = prepare_with(env, monkeypatch, ["big.md"], content=(b"word " * 19 + b"word\n") * 2_000)  # 2,000 lines of 100 bytes: not big, not long  # 200 KB -> 50k tokens
    assert plan["content_tokens"] == 50_000
    assert plan["estimated_input_tokens"] == int(50_000 * kg.DEFAULT_CONTENT_MULTIPLIER) + 60_000


def test_prune_only_estimate_is_zero_not_unknown(env, monkeypatch, capsys):
    ctx, plan = prepare_with(env, monkeypatch, [], deleted=["/x/staging/docs/gone.md"])
    assert plan["estimated_input_tokens"] == 0 and plan["over_cap"] is False
    assert "prune only" in capsys.readouterr().out


def test_finish_learns_the_content_multiplier(env, monkeypatch, capsys):
    ctx, plan = prepare_with(env, monkeypatch, ["a.md"], content=b"word word word word word word word\n" * 1_000 + b"word " * 1_000,  # 10k content tokens, short lines
                             cost={"runs": [{"input_tokens": 5, "files": 1}]})
    assert plan["cost_runs_before"] == 1 and plan["multiplier_source"] == "kg.yaml / default"
    assert plan["read_content_tokens"] == 10_000 and plan["parsed_content_tokens"] == 0
    cost = kg.read_json(ctx.out / "graphify-out/cost.json")
    cost["runs"].append({"input_tokens": 60_000 + 25_000, "files": 1})  # 1 agent overhead + 2.5 x content
    kg.write_json(ctx.out / "graphify-out/cost.json", cost)
    kg.write_json(ctx.kgdir / "state.json", {"curated_head": kg.git(ctx.repo, "rev-parse", "HEAD")})
    kg.cmd_graph_finish(argparse.Namespace(repo=str(env.repo)))
    assert "read-content multiplier 2.50" in capsys.readouterr().out
    assert kg.learned_multiplier(ctx) == 2.5
    _, plan2 = prepare_with(env, monkeypatch, ["b.md"], content=b"word word word word word word word\n" * 1_000 + b"word " * 1_000)
    assert plan2["content_multiplier"] == 2.5 and plan2["multiplier_source"] == "learned from the last run"


def test_deferred_clusters_block_apply_and_point_to_curate(env):
    # bug 2: clusters held back by max_llm_clusters_per_run must not be silently skipped
    ctx = env.ctx()
    ctx.work.mkdir(parents=True, exist_ok=True)
    (ctx.work / "work/queue").mkdir(parents=True, exist_ok=True)
    kg.write_json(ctx.work / "analysis.json", {"files": [], "clusters": [
        {"id": "c1", "members": ["docs/a.md", "docs/b.md"], "queued": False, "reviewed": False, "deferred": True}]})
    rs = kg.review_state(ctx)
    assert rs["deferred"] == ["c1"] and not rs["needs_verdict"]
    head = kg.git(ctx.repo, "rev-parse", "HEAD")
    kg.write_json(ctx.kgdir / "state.json", {"curated_head": head})
    who, what = kg.next_step(ctx)
    assert who == "kg" and what.startswith("curate") and "1 cluster(s) deferred" in what
    args = argparse.Namespace(repo=ctx.repo, allow_any_branch=False, allow_unreviewed=False, skip_related=True)
    with pytest.raises(SystemExit) as e:
        kg.cmd_apply(args, ctx)
    assert e.value.code == kg.EXIT_REVIEW


def test_link_state_reports_missing_target(env):
    # bug 5: a correct symlink whose folder was deleted is not "ok"
    ctx = env.ctx()
    (ctx.out / "graphify-out").mkdir(exist_ok=True)
    kg.place_link(ctx.repo / "graphify-out", ctx.out / "graphify-out")
    assert dict((n, s) for n, s, _ in kg.link_state(ctx))["graphify-out"] == "ok"
    (ctx.out / "graphify-out").rmdir()
    assert dict((n, s) for n, s, _ in kg.link_state(ctx))["graphify-out"] == "target missing"


def test_preflight_prints_the_failing_state(env, capsys):
    # bug 5: a failed check says what is wrong, not what would be right
    ctx = env.ctx()
    kg.cmd_preflight(argparse.Namespace(repo=str(env.repo), fix=False, install_shim=False))
    out = capsys.readouterr().out
    assert "codegraph index missing" in out and "[warn] codegraph index present" not in out


def test_link_citations_across_chunks(tmp_path):
    # bug 6: a citation extracted in one chunk is linked to the cited file's node from another chunk
    st = tmp_path / "staging"
    (st / "specs/adrs").mkdir(parents=True)
    (st / "specs/adrs/ADR-005-pdf-overlay.md").write_text("# ADR-005 PDF overlay\nFlat forms get a coordinate overlay.\n")
    g = {"nodes": [
        {"id": "adr5", "label": "ADR-005: PDF overlay", "source_file": "specs/adrs/ADR-005-pdf-overlay.md", "file_type": "document"},
        {"id": "cite_ok", "label": "ADR-005 (coordinate overlay)", "source_file": "docs/plan.md"},
        {"id": "cite_bare", "label": "ADR-5", "source_file": "docs/other.md"},
        {"id": "cite_other_scheme", "label": "ADR-005 — DB-per-tenant (code/ccm)", "source_file": "docs/legacy.md"},
        {"id": "mention", "label": "Overlay work (see ADR-005)", "source_file": "docs/x.md"}],
        "links": []}
    assert kg.link_citations(g, st) == 2
    linked = {(e["source"], e["target"]) for e in g["links"]}
    assert linked == {("cite_ok", "adr5"), ("cite_bare", "adr5")}  # other numbering scheme and mid-label mentions left alone
    assert kg.link_citations(g, st) == 0  # idempotent
    assert kg.link_citations(g, st, prefixes=()) == 0



def test_script_parsed_big_files_are_priced_apart_and_not_learned_from(env, monkeypatch, capsys):
    # a run that only re-extracts a big, script-parsed file must not drag the read-content multiplier down
    ctx, plan = prepare_with(env, monkeypatch, ["big.md"], content=b"word " * 100_000,  # 500 KB -> big file
                             cost={"runs": []})
    assert plan["parsed_content_tokens"] == 125_000 and plan["read_content_tokens"] == 0
    assert plan["estimated_input_tokens"] == int(125_000 * kg.PARSED_CONTENT_MULTIPLIER) + 60_000
    cost = kg.read_json(ctx.out / "graphify-out/cost.json")
    cost["runs"].append({"input_tokens": 61_000, "files": 1})  # nearly all overhead: the text was parsed, not read
    kg.write_json(ctx.out / "graphify-out/cost.json", cost)
    kg.write_json(ctx.kgdir / "state.json", {"curated_head": kg.git(ctx.repo, "rev-parse", "HEAD")})
    kg.cmd_graph_finish(argparse.Namespace(repo=str(env.repo)))
    assert "too little normally read content" in capsys.readouterr().out
    assert kg.learned_multiplier(ctx) is None


def test_learned_multiplier_averages_recent_read_runs_and_ignores_old_records(env):
    ctx = env.ctx()
    ctx.kgdir.mkdir(parents=True, exist_ok=True)
    rows = [{"step": "graph finish", "content_multiplier": 0.5},  # pre-fix record: no basis, ignored
            {"step": "graph finish", "content_multiplier": 1.0, "multiplier_basis": "read"},
            {"step": "graph finish", "content_multiplier": 2.0, "multiplier_basis": "read"},
            {"step": "graph finish", "content_multiplier": 1.8, "multiplier_basis": "read"},
            {"step": "graph finish", "content_multiplier": 2.2, "multiplier_basis": "read"}]
    (ctx.kgdir / "runs.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    assert kg.learned_multiplier(ctx) == 2.0  # mean of the last three read runs



def test_mostly_parsed_run_is_not_learned_from(env):
    # a little read content next to a big script-parsed file says nothing reliable about the read rate
    ctx = env.ctx()
    kg.write_json(ctx.out / "graphify-out/cost.json", {"runs": [{"input_tokens": 184_325, "files": 3}]})
    plan = {"content_tokens": 168_000, "read_content_tokens": 36_000, "parsed_content_tokens": 132_000,
            "parsed_content_multiplier": 0.5, "estimated_chunks": 2, "agent_overhead_tokens": 60_000,
            "cost_runs_before": 0}
    assert kg.measured_multiplier(ctx, plan) == {"input_tokens": 184_325}  # cost recorded, nothing learned
    plan.update(read_content_tokens=44_532, parsed_content_tokens=0, estimated_chunks=1)
    kg.write_json(ctx.out / "graphify-out/cost.json", {"runs": [{"input_tokens": 145_450, "files": 3}]})
    assert kg.measured_multiplier(ctx, plan)["multiplier"] == 1.92
