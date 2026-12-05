# QA request: `[Bug ID]` `[screen or output]`: `[symptom, in a few plain words]`

> **How to use this template:** The developer writes this document to tell QA what is wrong, why, what the fix changes, what the developers have already tested, and exactly what QA needs to do. QA replies in Jira (comments and attached evidence), not in this document. Code-level detail stays in the DEV bug report; link to it instead of copying it here.
>
> Write for QA in plain language: no code, file paths, or config keys. Send it at triage (fix proposed) and update it at each stage; the **Status** line and the per-part status in Section 3.2 say where things stand. Delete guidance text (in blockquotes) before sending. Mark any section that doesn't apply as "N/A: `<reason>`" rather than deleting it. Use absolute dates (YYYY-MM-DD) and test data only.

**Date:** `[YYYY-MM-DD]`  
**To:** QA (`[Name]`, assigned QA for `[Bug ID]`)  
**From:** `[Name, role, e.g. developer / report owner]`  
**Bug:** `[Bug ID, linked to Jira]`  
**DEV report:** `[link to <key>-<slug>-bug-report.md]`  
**Build or release under test:** `[build, config release or commit; "None yet" at triage]`  
**Status:** ☐ Triaged, fix proposed ☐ Fix in QA ☐ Partly fixed (`[which part]`) ☐ Fixed, awaiting QA  
`[One sentence in bold saying what has and hasn't been changed, e.g. "**Nothing has been fixed yet.**"]`

---

## TL;DR

> At most five bullets. Someone who reads only this should know what to do next.

- **The bug:** `[What QA sees and how many fields or behaviours actually fail.]`
- **The cause:** `[One line, plain language.]`
- **The fix:** `[What changes, in how many parts, and what is deployed so far.]`
- **What we need from you:** `[The steps to start now, and what waits for which release.]`
- **Watch out for:** `[Anything out of scope, or expected to stay wrong in this release.]`

---

## 1. The problem

> Describe the bug as QA reported it. QA already has the reproduction steps, so give the data needed to rerun it, not a step-by-step walkthrough.

**What's wrong:** `[What the user sees, on which screen or output, under what conditions.]`

**Who it affects:** `[Plain-language consequence, e.g., "The order confirmation shows the billing name instead of the delivery name."]`

| Field / behaviour | Expected | Actual | Evidence reference |
|---|---|---|---|
| `[ ]` | `[ ]` | `[ ]` | `[ ]` |
| `[ ]` | `[ ]` | `[ ]` | `[ ]` |

**Also wrong but not reported:** `[Things wrong in the evidence that QA didn't list, and whether they are in scope. Or "None".]`

| Item | Value |
|---|---|
| **Environment** | `[☐ one box per environment in the project profile]` |
| **Screen / output and version** | `[ ]` |
| **Variant** | `[e.g., region, product or account type]` |
| **Case used** | `[Test record ID, key field values]` |
| **Evidence reviewed** | `[Files, screenshots, logs, payloads: one line each]` |

---

## 2. Root cause

> Plain language: what goes wrong and in which part (components named in the project profile). Label every statement **verified** (seen in an output, in logs or in a payload) or **assumed** (worked out from the configuration, not yet seen). QA should know which parts are still guesses.

- **`[Symptom 1]`:** `[Why it happens.]` *(verified / assumed)*
- **`[Symptom 2]`:** `[Why it happens.]` *(verified / assumed)*

**Where else it shows up:** `[Other screens, outputs, variants or flows that share the cause, with counts, e.g., "The same code is used on 4 screens that list past orders."]`

**Ruled out:** `[Causes the developers checked and excluded, or "None".]`

Full technical detail: `[link to DEV report, Section 6]`.

---

## 3. The fix

> Describe the fix as behaviour QA can see, not as code. Split it into parts when parts ship separately or depend on another team.

### 3.1 Before and after

| Field / behaviour | Before the fix | After the fix |
|---|---|---|
| `[ ]` | `[ ]` | `[ ]` |
| `[ ]` | `[ ]` | `[ ]` |

### 3.2 How it is delivered

| Part | What it fixes | Delivered as | Depends on | Status |
|---|---|---|---|---|
| `[A]` | `[ ]` | `[☐ one box per delivery type in the project profile]` | `[ ]` | ☐ Proposed ☐ In progress ☐ Blocked ☐ In QA ☐ Done |
| `[B]` | `[ ]` | `[☐ one box per delivery type in the project profile]` | `[ ]` | ☐ Proposed ☐ In progress ☐ Blocked ☐ In QA ☐ Done |

**Expected to stay wrong until a later part ships:** `[e.g., "The delivery date stays blank after part A. Please don't fail part A on it." Or "None".]`

---

## 4. Our test results

> List what the developers actually ran. At triage, write "Not yet run" in the Result column. Never mark a test passed unless it was run.

| Test | What it proves | Result | Evidence |
|---|---|---|---|
| `[e.g., automated test for <screen or output>]` | `[ ]` | ☐ Pass ☐ Fail ☐ Not yet run | `[link, build or file]` |
| `[e.g., local run of the reported case]` | `[ ]` | ☐ Pass ☐ Fail ☐ Not yet run | `[ ]` |

**Not covered by our tests, needs QA:**

- `[e.g., "No test runs the whole flow end to end."]`
- `[e.g., "No refunded order in our test data."]`

> Each item here should lead to a step in Section 5.

---

## 5. What we need from QA

> One row per action. Decisions are ordinary rows that start with a verb ("Agree…", "Confirm…"). If a decision is shared with other tickets, say so in the row: "Applies to `<keys>` too; decide once." Order rows by when they can start.

- **Steps `[n–n]`: start now.** They don't need the fix.
- **Steps `[n–n]`: after `[part A]` is in QA.** The developer will tell you when it is deployed.
- **Steps `[n–n]`: after `[part B]` is in QA.**

| # | What to do | What we're assuming (not yet seen) | If the assumption is wrong | What to send back | When |
|---|---|---|---|---|---|
| 1 | `[ ]` | `[ ]` | `[ ]` | `[ ]` | Now |
| 2 | `[ ]` | `[ ]` | `[ ]` | `[ ]` | After `[part A]` |
| 3 | `[ ]` | `[ ]` | `[ ]` | `[ ]` | After `[part B]` |

### Now

#### 1. `[Step title]`

**Risk.** `[What could be wrong, and what it would cost.]`

**Request.** `[Exactly what to do, with the case data. Say what you expect to see.]`

### After `[part A]`

`[What has to be deployed first, and what is expected to stay wrong in this release.]`

#### 2. `[Step title]`

**Risk.** `[ ]`

**Request.** `[ ]`

| Case | Input | `[Field 1]` | `[Field 2]` |
|---|---|---|---|
| A. `[Original case]` | `[ ]` | `[ ]` | `[ ]` |
| B. `[Variant]` | `[ ]` | `[ ]` | `[ ]` |

### After `[part B]`

#### 3. `[Step title]`

**Risk.** `[ ]`

**Request.** `[ ]`

> Include the project profile's QA retest checklist in the last retest step where it applies.

---

## 6. Done when

> The conditions under which QA can pass the ticket in Jira.

- ☐ `[Original case shows the expected values in every field listed in Section 1]`
- ☐ `[Every "Now" decision is recorded in Jira]`
- ☐ `[Every step in Section 5 is passed, or its failure is logged and accepted by the BA]`
- ☐ No new S1 or S2 defects caused by this fix
- ☐ Evidence attached in Jira for each passed step
