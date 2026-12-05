# QA resolution request: `[Bug ID]` `[screen or output]`: `[what was fixed, in a few plain words]`

> **How to use this template:** The developer writes this **after** a bug is marked resolved. It tells QA what actually changed, what has already been checked, and exactly what QA needs to test. It is based on the DEV bug resolution report; link to that report for technical detail instead of copying it. Each section's "Maps to" note names the matching section in the QA request.
>
> Write for QA in plain language: no code, file paths, or config keys. Say "orders placed from outside the country", not the name of a config key.
>
> State something as done or passed only when the DEV report labels it **Confirmed**. Anything else must say so in plain words: "we believe…", "not yet checked", or "we couldn't find a record of…".
>
> Mark a section that doesn't apply as "N/A: `<reason>`" rather than deleting it. Use absolute dates (YYYY-MM-DD) and test data only. Delete guidance text (in blockquotes) before sending.

**Date:** `[YYYY-MM-DD]`  
**To:** QA (`[Name]`, assigned QA for `[Bug ID]`)  
**From:** `[Name, role]`  
**Bug:** `[Bug ID, linked to Jira]`  
**DEV report:** `[link to <key>-<slug>-resolution-dev.md]`  
**Release under test:** `[release, config release or build that contains the fix; "Not confirmed" if unknown]`  
**Status:** ☐ Fixed and checked by developers ☐ Fixed, developer checks incomplete ☐ Fix not confirmed  
`[One sentence in bold saying what is known to be fixed and what isn't.]`

---

## TL;DR

> Maps to: TL;DR. At most five bullets.

- **What was wrong:** `[ ]`
- **What changed:** `[ ]`
- **What's already checked:** `[ ]`
- **What we need from you:** `[ ]`
- **Watch out for:** `[Anything not fixed, out of scope, or not yet confirmed.]`

---

## 1. What changed

> Maps to: Sections 1 and 3.1. One row per behavior that changed. Section 4 tests every row.

| # | Where QA sees it | Before | After |
|---|---|---|---|
| 1 | `[screen, output or field]` | `[ ]` | `[ ]` |

---

## 2. What has already been checked

> Maps to: Section 4. List only checks with evidence. "Not run" is allowed. Never write "Pass" without a record.

| Check | Who | Date | Result | Evidence |
|---|---|---|---|---|
| `[e.g., automated test for the reported cases]` | `[Dev / QA]` | `[YYYY-MM-DD]` | ☐ Pass ☐ Fail ☐ Not run | `[attachment, build or report section]` |

**Not covered yet, needs QA:**

- `[ ]`

---

## 3. Before you start

> Maps to: Section 3.2.

- **Environment:** `[e.g., the QA environment in the project profile]`
- **What must be deployed there:** `[the release, described in plain words, e.g. "the 2026-01-15 release for Part A"]`
- **Settings or setup:** `[plain-language description, or "None"]`
- **Test data:** `[record numbers, account types, variants; test data only]`
- **Access:** `[roles or logins QA needs]`

---

## 4. Test scenarios

> Maps to: Section 5. Each scenario traces to a row in Section 1. Cover the primary case first, then positive, negative, boundary and edge cases.

| ID | Type | Covers change # | Steps | Test data | Expected result |
|---|---|---|---|---|---|
| S1 | `[Primary / Positive / Negative / Boundary / Edge]` | `[1]` | `[numbered, one action each]` | `[ ]` | `[ ]` |

---

## 5. Regression and integration checks

> Areas the fix could affect, beyond the reported case.

| ID | Area | Why it might be affected | Steps | Expected result |
|---|---|---|---|---|
| G1 | `[e.g., the same screen for another variant]` | `[ ]` | `[ ]` | `[ ]` |
| I1 | `[e.g., sending the order to the payment service]` | `[ ]` | `[ ]` | `[ ]` |

---

## 6. Known limitations and open risks

- **Not fixed by this change:** `[ ]`
- **Not yet confirmed:** `[ ]`
- **Depends on:** `[other tickets, releases or decisions]`

---

## 7. Done when

> Maps to: Section 6. Tick nothing QA hasn't confirmed.

- ☐ `[Every row in Section 1 shows the "After" behavior]`
- ☐ `[Every scenario in Section 4 has passed, or its failure is logged in Jira]`
- ☐ `[Regression and integration checks in Section 5 have passed]`
- ☐ `[Open risks in Section 6 are accepted by the BA or logged as follow-ups]`

---

## How to reply

Reply in Jira with comments and attached evidence (screenshots, generated PDFs), not in this document.
