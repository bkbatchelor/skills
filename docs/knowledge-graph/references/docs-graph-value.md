# When the docs graph pays: the benchmark behind the rules

The rules in SKILL.md ("When the docs graph pays") come from these findings. Read this when choosing between `graph.refresh: always` and `on_request`, or when the user asks whether the docs graph is worth its cost.

A benchmark on a real repository (18 developer questions, several setups, three runs each, graded blind, with false claims rechecked against the sources) found:

- **The curated text did the work.** Sessions that could search `~/curated/<repo>/staging/` scored highest, mostly because Word, Excel, PDF and PowerPoint files become searchable text. The docs graph built from that same text added nothing on top, and its build cost several times the curation reviews.
- **With a pointer to the curated text in the agent instructions, agents left the docs graph alone**, and lost no quality.
- **A "query the graphs first" instruction made things worse:** about a quarter more tokens than plain search and the most false claims, because the agent queried the graph and then read the files anyway. A graph summary linked to the wrong document produced a wrong citation.
- **The code graph helped on its own kind of question** (callers and change impact) and costs no model tokens to refresh.

A docs graph earns its cost when many questions are about links between documents (paths, citations, groups), or when the corpus is too large to search well. Before relying on it, test that on your own questions with the `kg-benchmark` skill, which runs the same comparison (isolated setups, blind grading, audited false claims) on any repo.
