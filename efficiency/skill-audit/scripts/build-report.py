#!/usr/bin/env python3
"""Fill assets/report-template.html from a JSON data file and write the report.

Usage: python3 -I build-report.py data.json out.html

data.json keys (all strings are escaped here; do not pre-escape):
  date, scope, status {class: ok|warn|bad|info, text}
  tldr: [str]
  tiles: [{label, value, chip?: {class, text}}]
  checks_note: str          (checks run, partial, skipped, data sent to OpenRouter)
  table_note: str
  skills: [{name, harness, score, gate: pass|incomplete|fail, high_crit,
            listing_tokens, lines, duplicates, broken_refs, repeated, notes}]
  config: [{area, status: ok|warn|info, detail}]
  recommendations: [{severity: critical|high|medium|low, file, problem, saving, fix}]
  log: [{script, args, exit, output}]
  log_notes: [str]
"""
import html, json, os, sys

e = html.escape
HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "..", "assets", "report-template.html")
GATE = {"pass": "ok", "incomplete": "warn", "fail": "bad"}
SEV = {"critical": "bad", "high": "bad", "medium": "warn", "low": "info"}
ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
CFG = {"ok": "ok", "warn": "attention", "info": "note"}
COLS = ["Skill", "Claude Code", "Score", "Gate", "High+crit", "Listing tokens",
        "SKILL.md lines", "Duplicates", "Broken refs", "Repeated content", "Notes"]


def num(v):
    return f'<td class="num">{e(str(v))}</td>'


def main(data_path, out_path):
    d = json.load(open(data_path))
    st = d["status"]
    skill_rows = "".join(
        f'<tr><th>{e(s["name"])}</th><td><span class="chip {"ok" if s["harness"] == "loads" else "bad"}">{e(s["harness"])}</span></td>'
        f'{num(s["score"])}<td><span class="chip {GATE[s["gate"]]}">{e(s["gate"])}</span></td>'
        f'{num(s["high_crit"])}{num(s["listing_tokens"])}{num(s["lines"])}{num(s["duplicates"])}{num(s["broken_refs"])}'
        f'<td>{e(s.get("repeated", "ok"))}</td><td>{e(s.get("notes", ""))}</td></tr>'
        for s in sorted(d["skills"], key=lambda s: s["name"]))
    tiles = "".join(
        f'<div class="card tile"><div class="label">{e(t["label"])}</div><div class="value">{e(str(t["value"]))}</div>'
        + (f'<span class="chip {t["chip"]["class"]}">{e(t["chip"]["text"])}</span>' if t.get("chip") else "")
        + "</div>" for t in d["tiles"])
    recs = "".join(
        f'<li class="card"><h3><span class="chip {SEV[r["severity"]]}">{r["severity"]}</span> {e(r["file"])}</h3>'
        f'<p>{e(r["problem"])}</p><p class="muted">Context saving: {e(r.get("saving", "none"))}</p>'
        f'<pre><code>{e(r["fix"])}</code></pre></li>'
        for r in sorted(d["recommendations"], key=lambda r: ORDER[r["severity"]]))
    cfg = "".join(
        f'<tr><th>{e(c["area"])}</th><td><span class="chip {c["status"]}">{CFG[c["status"]]}</span></td><td>{e(c["detail"])}</td></tr>'
        for c in d["config"])
    log = "".join(
        f'<tr><td class="mono">{e(l["script"])}</td><td class="mono">{e(l["args"])}</td><td>{e(l["exit"])}</td><td class="mono">{e(l["output"])}</td></tr>'
        for l in d["log"])
    rep = {
        "DATE": e(d["date"]), "SCOPE": e(d["scope"]),
        "STATUS_CLASS": st["class"], "STATUS_TEXT": e(st["text"]),
        "TLDR": "".join(f"<li>{e(x)}</li>" for x in d["tldr"]),
        "TILES": tiles, "CHECKS_NOTE": e(d["checks_note"]), "TABLE_NOTE": e(d["table_note"]),
        "SKILL_HEAD": "".join(f"<th data-sort>{c}</th>" for c in COLS),
        "SKILL_ROWS": skill_rows, "CONFIG_ROWS": cfg, "RECS": recs, "LOG_ROWS": log,
        "LOG_NOTES": "".join(f"<li>{e(x)}</li>" for x in d["log_notes"]),
    }
    out = open(TPL).read()
    for k, v in rep.items():
        out = out.replace("{{" + k + "}}", v)
    left = [w for w in ("{{",) if w in out]
    if left:
        sys.exit("error: unfilled placeholder in output")
    open(out_path, "w").write(out)
    print(out_path)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
