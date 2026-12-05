# Document questions

For questions about docs, specs, decision records and config notes. Decide this for this repo and for each related repo. Use graphs read-only: never build, update or curate them. The curated folder is `~/curated/<repo>/`; the docs graph is built from it, so check the folder first.

*Is the curated copy current?*
1. If `~/curated/<repo>/kg.yaml` exists and `kg` is installed, run `kg status --repo <path>`. Current means it was curated at the repo's HEAD and no document has uncommitted changes.
2. Otherwise compare against `.docs-curator/analysis.json`: any source document (Markdown, text, Word, PDF and so on) added, changed or removed since it was written means outdated.
3. If neither check can decide, treat it as outdated.

| Curated folder | Docs graph | Do |
|---|---|---|
| Current | Current | `graphify query "<question>" --graph ~/curated/<repo>/graphify-out/graph.json`. Use the profile's graph path for a related repo if it gives one |
| Current | Missing, older than the curated folder, or graphify not installed | Text search `~/curated/<repo>/staging/` |
| Missing or outdated | Any | Use neither. Search the source docs and specs, converting relevant Word and PDF files into the scratchpad |

When you fall back, say in the reply what was skipped and why, and suggest refreshing with the `knowledge-graph` skill.
