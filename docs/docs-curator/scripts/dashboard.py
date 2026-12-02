#!/usr/bin/env python3
"""Build a one-file HTML dashboard from a docs-curator output folder.

  dashboard.py --out OUT [--file PATH]

Reads OUT/.docs-curator/ (analysis.json, decisions.jsonl, conflicts.json, decision_checks.json,
state.json, changes.json, work/) and writes OUT/dashboard.html, or PATH. Standard library only, no
network, nothing is read from or written to the source folder. Works after `analyze` alone (review
progress) and after `apply` (decisions, conflicts, checks).
"""
import argparse
import json
import sys
from pathlib import Path


def load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def load_rows(path):
    rows = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    except (OSError, ValueError):
        pass
    return rows


def collect(out):
    work = out / ".docs-curator"
    if not work.is_dir():
        sys.exit(f"error: {work} not found; run curate.py analyze first")
    an = load(work / "analysis.json", {})
    state = load(work / "state.json", {})
    decisions = load_rows(work / "decisions.jsonl")
    vdir = work / "work" / "verdicts"
    verdict_ids = {p.stem for p in vdir.glob("*.json")} if vdir.is_dir() else set()
    clusters = []
    for c in an.get("clusters", []):
        review = c.get("review", {})
        clusters.append({
            "id": c["id"], "members": len(c["members"]), "queued": c.get("queued", False), "deferred": c.get("deferred", False),
            "reviewed": c["id"] in verdict_ids, "tier": review.get("tier", ""), "model": review.get("model", ""),
            "reasons": review.get("reasons", []),
        })
    checks = load(work / "decision_checks.json", {"checks": [], "unlinked": []})
    return {
        "source": an.get("source", ""), "out": str(out), "backend": an.get("backend", ""), "updated": state.get("updated", ""),
        "applied": bool(decisions),
        "decisions": [{k: r.get(k) for k in ("path", "action", "reason", "kept_instead", "confidence")} for r in decisions],
        "clusters": clusters, "conflicts": load(work / "conflicts.json", []),
        "checks": checks.get("checks", []), "unlinked": checks.get("unlinked", []),
        "collisions": an.get("collisions", []), "anomalies": an.get("anomalies", []),
        "changes": load(work / "changes.json", None), "files": len(an.get("files", [])),
    }


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>docs-curator dashboard</title>
<style>
:root{--bg:#f6f7f9;--card:#fff;--ink:#1b1f24;--mute:#5f6b7a;--line:#dfe3e8;--ok:#1a7f4b;--warn:#b26a00;--bad:#c2362b;--info:#2c6bd6;--bar:#2c6bd6}
@media(prefers-color-scheme:dark){:root{--bg:#12151a;--card:#1b2027;--ink:#e6e9ee;--mute:#9aa6b5;--line:#2b323c;--ok:#4cc38a;--warn:#e0a13a;--bad:#ef6b60;--info:#6aa0ff;--bar:#6aa0ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 system-ui,sans-serif}
main{max-width:1100px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:16px;margin:0 0 12px}
.sub{color:var(--mute);font-size:12px;word-break:break-all}
.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));margin:20px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:16px}
.grid .card{margin:0}.num{font-size:28px;font-weight:650;line-height:1.1}.lbl{color:var(--mute);font-size:12px}
.row{display:grid;grid-template-columns:minmax(120px,240px) 1fr 48px;gap:8px;align-items:center;margin:5px 0;font-size:13px}
.track{background:var(--line);border-radius:4px;height:12px;overflow:hidden}.fill{height:100%;background:var(--bar)}
.row b{text-align:right}table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top;word-break:break-word}
th{color:var(--mute);font-weight:600;cursor:pointer;white-space:nowrap}
.tag{display:inline-block;padding:1px 8px;border-radius:99px;font-size:11px;border:1px solid currentColor}
.ok{color:var(--ok)}.warn{color:var(--warn)}.bad{color:var(--bad)}.info{color:var(--info)}
input,select{background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:6px 8px;font:inherit}
.bar{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px}.bar input{flex:1;min-width:160px}
blockquote{margin:4px 0;padding-left:10px;border-left:3px solid var(--line);color:var(--mute)}
.scroll{overflow-x:auto}.empty{color:var(--mute)}code{font:12px ui-monospace,monospace}
</style></head><body><main id="app"></main>
<script id="data" type="application/json">__DATA__</script>
<script>
const D=JSON.parse(document.getElementById('data').textContent);
const $=(t,a,...k)=>{const e=document.createElement(t);for(const[x,v]of Object.entries(a||{}))x==='class'?e.className=v:e.setAttribute(x,v);for(const c of k.flat())e.append(c==null?'':c);return e};
const app=document.getElementById('app');
const count=(a,f)=>a.reduce((m,x)=>(m[f(x)]=(m[f(x)]||0)+1,m),{});
const card=(title,...k)=>$('section',{class:'card'},$('h2',{},title),...k);
const empty=t=>$('div',{class:'empty'},t);
function bars(obj){const max=Math.max(1,...Object.values(obj));const w=$('div');
 Object.entries(obj).sort((a,b)=>b[1]-a[1]).forEach(([k,v])=>w.append($('div',{class:'row'},$('span',{},k),
 $('div',{class:'track'},$('div',{class:'fill',style:`width:${v/max*100}%`})),$('b',{},v))));
 return Object.keys(obj).length?w:empty('none')}
function tile(n,l,cls){return $('div',{class:'card'},$('div',{class:'num '+(cls||'')},n),$('div',{class:'lbl'},l))}
const act=count(D.decisions,d=>d.action);
const cl=D.clusters, queued=cl.filter(c=>c.queued), done=queued.filter(c=>c.reviewed);
const skipped=(act.unreadable||0)+(act.not_ingestible||0);

app.append($('h1',{},'docs-curator dashboard'),
 $('div',{class:'sub'},'Source: '+D.source),$('div',{class:'sub'},'Output: '+D.out+(D.updated?'  ·  updated '+D.updated:'')+'  ·  embedding: '+D.backend));
app.append($('div',{class:'grid'},
 tile(D.files,'files scanned'),
 tile(D.applied?(act.include||0):'–','staged','ok'),
 tile(D.applied?(act.exclude||0):'–','excluded'),
 tile(D.applied?skipped:'–','unreadable / not ingestible',skipped?'warn':''),
 tile(D.applied?D.conflicts.length:'–','conflicts',D.conflicts.length?'bad':'ok'),
 tile(done.length+' / '+queued.length,'clusters reviewed',done.length<queued.length?'warn':'ok')));
if(!D.applied)app.append(card('Not applied yet',empty('Run apply to see decisions, conflicts and checks. Review progress below is live.')));

if(D.changes)app.append(card('Last update',bars({added:(D.changes.added||[]).length,modified:(D.changes.modified||[]).length,removed:(D.changes.removed||[]).length,'stale verdicts':(D.changes.stale_verdicts||[]).length})));

app.append(card('Decisions by reason',bars(count(D.decisions.filter(d=>d.action!=='include'),d=>d.action+' · '+d.reason))));

const rt=$('table',{},$('tr',{},...['Cluster','Members','Tier','Model','Why deep','Status'].map(h=>$('th',{},h))));
cl.forEach(c=>{const st=c.deferred?['deferred','warn']:!c.queued?['no review needed','info']:c.reviewed?['reviewed','ok']:['waiting','warn'];
 rt.append($('tr',{},$('td',{},$('code',{},c.id)),$('td',{},c.members),$('td',{},c.tier),$('td',{},c.model),$('td',{},c.reasons.join(', ')),$('td',{},$('span',{class:'tag '+st[1]},st[0]))))});
app.append(card('Review queue',cl.length?$('div',{class:'scroll'},rt):empty('no clusters')));

const cc=card('Conflicts ('+D.conflicts.length+')');
D.conflicts.forEach(c=>{const d=$('div',{style:'margin-bottom:14px'},$('b',{},c.topic||c.cluster_id),$('div',{class:'sub'},c.rationale||''));
 (c.statements||[]).forEach(s=>d.append($('blockquote',{},'“'+s.quote+'”',$('div',{class:'sub'},s.path+(s.location?' · '+s.location:'')+(s.verified===false?' · quote not verified':'')))));cc.append(d)});
if(!D.conflicts.length)cc.append(empty('none'));app.append(cc);

if(D.checks.length||D.unlinked.length){const t=$('table',{},$('tr',{},...['Result','Detail'].map(h=>$('th',{},h))));
 D.checks.forEach(c=>t.append($('tr',{},$('td',{},$('span',{class:'tag '+(c.result==='conflict'?'bad':'warn')},c.result||c.kind||'check')),$('td',{},$('code',{},JSON.stringify(c))))));
 app.append(card('Requirements vs ADRs',$('div',{class:'scroll'},t),D.unlinked.length?$('div',{class:'sub'},'Unlinked: '+D.unlinked.map(u=>typeof u==='string'?u:(u.path||u.id||JSON.stringify(u))).join(', ')):''))}

const fl=card('Collisions and naming');
D.collisions.forEach(c=>fl.append($('div',{},$('b',{},c.id),' in ',(c.sites||[]).map(s=>s.path).filter((v,i,a)=>a.indexOf(v)===i).join(', '))));
D.anomalies.forEach(a=>fl.append($('div',{},$('span',{class:'tag warn'},a.kind),' ',(a.paths||[]).join(', '),a.kept?' (kept '+a.kept+')':'')));
if(!D.collisions.length&&!D.anomalies.length)fl.append(empty('none'));app.append(fl);

const tb=$('table'),q=$('input',{placeholder:'Filter by path…'}),sel=$('select',{},$('option',{value:''},'All actions'),...Object.keys(act).map(a=>$('option',{value:a},a)));
let sortKey='path',asc=true;
function draw(){tb.replaceChildren($('tr',{},...['path','action','reason','kept_instead'].map(k=>{const h=$('th',{},k+(k===sortKey?(asc?' ▲':' ▼'):''));h.onclick=()=>{asc=sortKey===k?!asc:true;sortKey=k;draw()};return h})));
 D.decisions.filter(d=>(!sel.value||d.action===sel.value)&&d.path.toLowerCase().includes(q.value.toLowerCase()))
 .sort((a,b)=>String(a[sortKey]||'').localeCompare(String(b[sortKey]||''))*(asc?1:-1)).slice(0,500)
 .forEach(d=>tb.append($('tr',{},$('td',{},d.path),$('td',{},$('span',{class:'tag '+(d.action==='include'?'ok':d.action==='exclude'?'info':'warn')},d.action)),$('td',{},d.reason),$('td',{},d.kept_instead||''))))}
q.oninput=sel.onchange=draw;draw();
app.append(card('All files ('+D.decisions.length+', first 500 shown)',$('div',{class:'bar'},q,sel),$('div',{class:'scroll'},tb)));
</script></body></html>
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="Write an offline HTML dashboard for a docs-curator output folder.")
    ap.add_argument("--out", required=True, help="the curation output folder (holds .docs-curator/)")
    ap.add_argument("--file", help="where to write the page (default: OUT/dashboard.html)")
    args = ap.parse_args(argv)
    out = Path(args.out).expanduser().resolve()
    data = collect(out)
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    target = Path(args.file).expanduser() if args.file else out / "dashboard.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(PAGE.replace("__DATA__", payload), encoding="utf-8")
    print(f"dashboard: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
