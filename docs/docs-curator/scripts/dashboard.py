"""Render one `apply` run as a self-contained HTML dashboard (`<out>/.docs-curator/dashboard.html`).

The same data as REPORT.md, from the same in-memory objects, with no list cut short. Everything taken from
the documents is HTML-escaped. Standard library only; kept 3.10-compatible.
"""
from __future__ import annotations

import collections
import datetime as dt
import html
import re
from pathlib import Path

TEMPLATE = Path(__file__).with_name("dashboard_template.html")
DUPLICATE_REASONS = ("exact_duplicate", "format_duplicate", "near_duplicate")
FLAG_REASONS = ("near_duplicate_flag", "subsumed_flag", "low_confidence_keep")


def esc(value):
    return html.escape(str(value), quote=True)


def code(value):
    return f"<code>{esc(value)}</code>"


def paths(items):
    return ", ".join(code(x) for x in items)


def ul(items):
    if not items:
        return '<p class="muted">none</p>'
    return '<ul class="items">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def group(title, items, level="warn"):
    chip = f' <span class="chip {level if items else "ok"}">{len(items)}</span>'
    return f"<h3>{esc(title)}{chip}</h3>\n{ul(items)}"


def quote(statement):
    where = f" ({esc(statement['location'])})" if statement.get("location") else ""
    flag = "" if statement["verified"] else ' <span class="chip bad">quote not verified</span>'
    text = f"<blockquote>{esc(statement['quote'])}</blockquote>" if statement["quote"] else ""
    return f"{code(statement['path'])}{where}{flag}{text}"


def finding(title, statements, rationale):
    why = f"<div>{esc(rationale)}</div>" if rationale else ""
    return f"<strong>{esc(title)}</strong>" + "".join(f"<div>{quote(s)}</div>" for s in statements) + why


def render(*, an, dec, files, verdicts, conflicts, checks, sidecars, warnings, out, source, run_id, code_exts, staged_name):
    by_reason = collections.defaultdict(list)
    for p, d in sorted(dec.items()):
        by_reason[d["reason"]].append(p)
    totals = collections.Counter(d["action"] for d in dec.values())

    when = dt.datetime.strptime(run_id, "%Y%m%dT%H%M%SZ").strftime("%Y-%m-%d %H:%M UTC")
    meta = (f"<span>Source: {code(source)}</span><span>Output: {code(out)}</span>"
            f"<span>Run: {code(run_id)}</span><span>{when}</span>")
    tiles = "".join(
        f'<div class="card tile"><div class="label">{label}</div><div class="value">{value}</div></div>'
        for label, value in (("Files scanned", len(files)), ("Staged", totals["include"]), ("Excluded", totals["exclude"]),
                             ("Unreadable", totals["unreadable"]), ("Not ingestible", totals["not_ingestible"])))

    # needs attention ----------------------------------------------------------------
    flagged = [f"{code(p)}: {r}, see {code(dec[p]['kept_instead'])}" for r in FLAG_REASONS for p in by_reason.get(r, [])]
    flagged += [f"{code(p)}: text-free document (staged with an empty body, no OCR)"
                for p, f in sorted(files.items()) if f["status"] == "text_free"]
    collisions = [f"<strong>{esc(c['id'])}</strong>: " + "; ".join(
        f"{code(s['path'])} ({esc(s['site'])}: {esc(s['title'] or '-')})" for s in c["sites"]) for c in an["collisions"]]
    names = [f"({esc(a['kind'])}) kept {code(a['kept'])}; also: {paths(p for p in a['paths'] if p != a['kept'])}"
             for a in an["anomalies"]]
    unreadable = [f"{code(p)}: {esc(dec[p]['reason'])} ({esc(dec[p]['evidence'].get('error', ''))})"
                  for p in by_reason.get("unreadable", []) + by_reason.get("conversion_failed", [])]
    reviewed = {v["cluster_id"] for v in verdicts}
    pending = [c for c in an["clusters"] if not c["reviewed"] and c["id"] not in reviewed]
    queue = [f"{code(c['id'])} {'(queued)' if c.get('queued') else '(deferred past max_llm_clusters_per_run)'}: {paths(c['members'])}"
             for c in pending]
    attention = [
        group("Conflicts", [finding(c["topic"], c["statements"], c["rationale"]) for c in conflicts], "bad"),
        group("Requirement-versus-ADR gaps and open questions",
              [finding(f"{c['kind']}: {c['topic']}", [x for x in (c["requirement"], c["adr"]) if x], c["rationale"]) for c in checks]),
        group("Unlinked requirements and ADRs", [f"{esc(u['type'])} {code(u['path'])}" for u in an.get("unlinked", [])]),
        group("Flagged but kept", flagged),
        group("Identifier collisions", collisions),
        group("Filed under conflicting names", names),
        group("Unreadable", unreadable, "bad"),
        group("Clusters pending review", queue),
        group("Warnings", [esc(w) for w in warnings]),
    ]

    # removed ------------------------------------------------------------------------
    groups = collections.defaultdict(list)
    for reason in DUPLICATE_REASONS:
        for p in by_reason.get(reason, []):
            groups[(dec[p]["kept_instead"], reason)].append(p)
    duplicates = [f"{code(kept)} kept; {reason}: {paths(ms)}"
                  for (kept, reason), ms in sorted(groups.items(), key=lambda kv: (str(kv[0][0]), kv[0][1]))]
    superseded = [f"{code(p)} superseded by {code(dec[p]['kept_instead'])}"
                  + (" (historical copy written)" if f"_curated/historical/{staged_name(p)}" in sidecars else "")
                  for p in by_reason.get("superseded", [])]
    others = [f"{code(p)}: {esc(d['reason'])}" for p, d in sorted(dec.items())
              if d["action"] == "exclude" and d["reason"] not in DUPLICATE_REASONS + ("superseded",)]
    removed = [group("Duplicates", duplicates, "info"), group("Superseded", superseded, "info"),
               group("Other exclusions", others, "info")]

    # reasons ------------------------------------------------------------------------
    # the same reasons, in the same order, as the file table's reason filter
    counts = collections.Counter(d["reason"] for d in dec.values())
    top = max(counts.values(), default=0)
    reasons = "\n".join(
        f'<div class="bar-row"><code>{esc(r)}</code><div class="bar" aria-hidden="true"><i style="width:{100 * n / top:.1f}%"></i></div>'
        f'<span class="num">{n}</span></div>'
        for r, n in sorted(counts.items())) or '<p class="muted">none</p>'

    if counts:
        reasons += f'\n<div class="bar-row total"><strong>Total</strong><span></span><span class="num">{sum(counts.values())}</span></div>'

    # file table ---------------------------------------------------------------------
    rows = []
    for p in sorted(files):
        d = dec[p]
        conf = "" if d["confidence"] is None else f"{d['confidence']:.2f}"
        rows.append(f"<tr><td><code>{esc(p)}</code></td><td>{esc(d['action'])}</td><td>{esc(d['reason'])}</td>"
                    f"<td>{esc(d['kept_instead'] or '')}</td><td>{conf}</td></tr>")

    def options(key):
        return "".join(f"<option>{esc(v)}</option>" for v in sorted({d[key] for d in dec.values()}))

    # run details --------------------------------------------------------------------
    typed = an.get("doc_types", {})
    by_src = collections.Counter(d.get("type_source") for d in typed.values())
    facts = [
        f"Embedding backend: {esc(an['backend'])}" + (f" ({esc(an['model'])})" if an.get("model") else ""),
        f"Clusters: {len(an['clusters'])}; reviewed (verdict present): {len(an['clusters']) - len(pending)}; pending: {len(pending)}",
        f"Conflicts recorded: {len(conflicts)}",
        f"Requirements: {sum(d['type'] == 'requirement' for d in typed.values())}; ADRs: {sum(d['type'] == 'adr' for d in typed.values())}; "
        f"typed by front matter ({by_src['front_matter']}), path globs ({by_src['path']}) or the classifier ({by_src['classifier']}).",
        f"Requirement-vs-ADR conflicts: {sum(c['topic'].startswith('[requirement vs ADR]') for c in conflicts)}",
    ]
    cl = an.get("classification") or {}
    if cl.get("enabled"):
        facts.append(f"Classifier: {cl.get('labels_applied', 0)} document(s) typed from labels; {cl.get('queued', 0)} still waiting for labels"
                     + (f"; {cl['deferred']} deferred past classify_max_docs_per_run." if cl.get("deferred") else "."))
    facts += [f"Guessed by the reviewer: {code(g.get('path'))} as {esc(g.get('type'))}" for v in verdicts for g in v["doc_type_guesses"]]
    code_skipped = sum(Path(p).suffix.lower() in code_exts for p in by_reason.get("not_ingestible", []))
    facts.append(f"Code files are never staged; {code_skipped} of the not ingestible files are source code.")
    facts.append(f"Curated tree: {code(Path(out) / 'staging')}")
    details = [ul(facts), group("Not ingestible", [code(p) for p in by_reason.get("not_ingestible", [])], "info"),
               group("Sidecars written into staging", [code(s) for s in sidecars], "info")]

    values = {"META": meta, "TILES": tiles, "ATTENTION": "\n".join(attention), "REMOVED": "\n".join(removed),
              "REASONS": reasons, "ACTIONS": options("action"), "REASON_OPTIONS": options("reason"),
              "ROWS": "\n".join(rows), "DETAILS": "\n".join(details)}
    # one pass, so a placeholder that appears inside a document's own text is never expanded
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: values[m.group(1)], TEMPLATE.read_text(encoding="utf-8"))
