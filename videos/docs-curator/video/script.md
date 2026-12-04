# docs-curator

## hook
Which of these files is current? [#copies] Big document folders collect {duplicates,|duplickits,} old revisions, and facts that contradict each other.

## intro
Meet {docs-curator|docs curator}, a skill, which is a set of instructions your coding agent follows. [#types] It turns Office, PDF, Markdown, text and data files into a deduplicated set of Markdown files. [#lock] Your originals are only ever read.

## phases
It works in three phases. [#analyze] Analyze: a script lists the files and groups the related ones. [#review] Review: the agent looks for outdated and contradicting documents. [#apply] Apply: a script builds the result.

## start
To start, just ask: curate these docs. [#needs] You'll need {uv|you vee}, the {heavy-file-ingestion|heavy file ingestion} skill, and {pdftotext|P D F to text} for PDFs. [#model] A small model downloads on first use.

## results {hold=2}
You get a staging folder of kept documents, [#conflicts] a list of conflicts with quotes, [#report] a report, and a dashboard that works offline. [#dash] It shows what was removed and why. [#check] Treat these as findings to check, not final decisions. [#scans] Scanned pages can't be read.

## agent
AI agents benefit from a curated folder too. [#less] They have fewer copies to read, and fewer old facts to pick up by mistake.

## examples
Ask how early to book travel. [#old] The old policy says 7 days. The curated folder keeps the new one, which says 14. [#hotel] Ask for the hotel limit, and the agent can check the conflict list and report both numbers. [#dupes] In our demo, it has 9 files to read instead of 12.

## notfor
It is for large folders with duplicates, old revisions or conflicting facts. [#not] For a single file, use {heavy-file-ingestion|heavy file ingestion}. [#code] For source code, use {code-graph|code graph}. [#graph] To build a graph, use {graphify|graffify}.

## outro
For a messy folder, try asking: which of these files are duplicates or outdated?

## summary {hold=2}
{docs-curator|docs curator} turns a messy folder into a clean copy, [#flags] flags what disagrees, [#safe] and never changes your originals.

## end {min=4 transition=cut}
