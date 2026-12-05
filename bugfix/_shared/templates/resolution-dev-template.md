# DEV - Bug Resolution Report: `[Bug ID]` `[component + symptom]`

> **How to use this template:** Write this report **after** a bug is marked resolved, to work out from the evidence how it was actually resolved. It looks back at what happened; the forward-looking lifecycle report is the DEV bug report. Each section's "Maps to" note names the matching section in that report.
>
> **Evidence rules:**
> - Every factual claim carries a label and at least one evidence ID from Section 3, for example **[Confirmed: E4]** or **[Inferred: E2, E7]**.
>   - **Confirmed**: the evidence says it directly.
>   - **Inferred**: a reasonable conclusion from the evidence, not stated anywhere.
>   - **Unverified**: something mentioned or implied that the evidence can't confirm.
>   - **Not Available**: information that's needed but couldn't be found.
> - Never treat a Jira status of Closed, Resolved or Done as proof of a fix. Never describe a proposed change as implemented, or a test as passed, without evidence.
> - Mark a section that doesn't apply as "N/A: `<reason>`", and a section with no evidence as "Not Available: `<what is missing>`". Never delete a section.
> - Keep technical identifiers exactly as they appear: file, class, method, config key, field, repo, commit SHA, PR number, environment.
> - Use absolute dates (YYYY-MM-DD) and test data only. Delete guidance text (in blockquotes) before publishing.

---

## 1. Report Metadata

> Maps to: Section 1.

| Field | Value |
|---|---|
| **Bug ID** | `[e.g., PROJ-123]` |
| **Title** | `[Concise, specific: component + symptom + condition]` |
| **Jira status (as exported)** | `[e.g., Resolved, exported YYYY-MM-DD]` |
| **Resolution status (from evidence)** | ☐ Implemented and validated ☐ Implemented, validation incomplete ☐ Implementation not confirmed ☐ Contradictory evidence |
| **Analysis date** | `[YYYY-MM-DD]` |
| **Analyzed by** | `[Name / agent]` |
| **Repos and HEADs analyzed** | `[repo @ branch @ short SHA, one per repo]` |
| **Related reports** | `[links to triage/fix DEV report and QA request, or "None found"]` |
| **Related tickets** | `[linked or co-delivered tickets, e.g. PROJ-124 (shared PR)]` |

---

## 2. Resolution Summary

> Maps to: Section 2.

**Verdict:** `[One line matching the Section 1 resolution status, with the deciding evidence IDs.]`

**Summary:**
`[One paragraph: what was broken, what caused it, what was changed, and how far validation goes. A non-engineer should be able to follow it.]`

---

## 3. Evidence Inventory

> List every source you used, even ones that turned out to be irrelevant (say so in "What it shows"). Number them E1, E2, …; the rest of the report cites these IDs.

Evidence: local Jira export `[ticket folder]`, not in repo. Ticket snapshot: `[YYYY-MM-DD]`.

| ID | Source type | Location / identifier | Date | What it shows |
|---|---|---|---|---|
| E1 | `[Ticket / Attachment / Commit / PR / Test / Log / Doc / Generated output]` | `[path, SHA, PR number or file name]` | `[YYYY-MM-DD]` | `[ ]` |
| E2 | | | | |

---

## 4. Root Cause

> Maps to: Section 6.2.

**Root cause:** `[Statement]` **[`<label>`: `<E-IDs>`]**

**How the defect was introduced:** `[Commit, config change or original gap, if known; otherwise "Not Available"]` **[`<label>`: `<E-IDs>`]**

**Defect classification:** ☐ Code ☐ Configuration ☐ Data ☐ Mapping ☐ Template ☐ Requirement gap ☐ Environment ☐ Process

---

## 5. Implemented Changes

> Maps to: Section 7.1. One row per change. "Shared with" names any other ticket delivered by the same commit or PR, so changes for that ticket aren't credited to this one.

| # | Repo | Commit / PR | Changed item (file / class / method / config key / field) | Change type | Description | Shared with | Label |
|---|---|---|---|---|---|---|---|
| C1 | `[ ]` | `[SHA / PR nnnn]` | `[ ]` | `[Code / Config / Data / Mapping / Test / Doc / Process]` | `[ ]` | `[ticket or "—"]` | **[`<label>`: `<E-IDs>`]** |

**Proposed but not implemented:** `[Changes found in analysis docs or comments with no matching commit, or "None"]`

---

## 6. How the Fix Works

> Maps to: Section 7.1.

**Before:** `[The data path or logic that produced the defect.]`

**After:** `[The same path after the change.]`

**Why this removes the root cause:** `[ ]` **[`<label>`: `<E-IDs>`]**

---

## 7. Impact

> Maps to: Section 5.4.

| Area | Affected items | Label |
|---|---|---|
| Components / services | `[ ]` | |
| Repositories | `[ ]` | |
| Screens / outputs / variants | `[ ]` | |
| Environments | `[ ]` | |
| Integrations | `[e.g., a call to a payment service]` | |
| User workflows | `[ ]` | |

---

## 8. Validation

> Maps to: Section 8. Never mark anything passed without evidence. Keep historical evidence (8.2) apart from tests re-run during this analysis (8.3).

### 8.1 Implementation Evidence

| Check | Evidence | Label |
|---|---|---|
| Change is merged to `[branch]` | `[merge commit / PR]` | |
| Change is in the deployed release | `[release / deploy record, or "Not Available"]` | |

### 8.2 Historical Test Evidence

| Test / artifact | What it proves | Result recorded | Evidence | Label |
|---|---|---|---|---|
| `[e.g., regression test, test record, generated output]` | `[ ]` | `[Pass / Fail / Not recorded]` | `[E-ID]` | |

### 8.3 Re-verified During This Analysis

| Command / check | Date | Result | Notes |
|---|---|---|---|
| `[exact command]` | `[YYYY-MM-DD]` | ☐ Pass ☐ Fail ☐ Not run (`[reason]`) | `[ ]` |

### 8.4 Validation by Environment

| Environment | Status | Evidence | Label |
|---|---|---|---|
| `[Development environment]` | `[ ]` | | |
| `[one row per other environment in the project profile]` | `[ ]` | | |

---

## 9. Caveats and Risks

> Maps to: Sections 7.2 and 10.

| # | Category | Description | Owner | Label |
|---|---|---|---|---|
| R1 | `[Caveat / Limitation / Assumption / Dependency / Risk / Edge case / Regression / Unresolved / Follow-up]` | `[ ]` | `[ ]` | **[`<label>`: `<E-IDs>`]** |

---

## 10. Contradictions

> Places where sources disagree: Jira status, comments, commits, PRs, tests, attachments. Write "None found" if there are none.

| # | Source A says | Source B says | What the evidence supports |
|---|---|---|---|
| X1 | `[claim]` (`[E-ID]`) | `[claim]` (`[E-ID]`) | `[ ]` |

---

## 11. Evidence Gaps

> Everything Not Available or Unverified that affects the verdict, and what would settle it.

| # | Missing or unverified item | Why it matters | Evidence that would close it | Who can provide it |
|---|---|---|---|---|
| G1 | `[ ]` | `[ ]` | `[ ]` | `[ ]` |
