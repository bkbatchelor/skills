# DEV - Bug Response Report

> **How to use this template:** Complete Sections 1-6 at triage, with Section 7 marked Proposed and the tests in Section 8.1 listed as proposed. Update Sections 7-9 during the fix, and complete Sections 9-11 after release. Delete guidance text (in blockquotes) before publishing. Mark any section that doesn't apply as "N/A" with a reason rather than deleting it.

---

## TL;DR

- **The problem:** `[ ]`
- **Root cause:** `[ ]`
- **Wider than reported:** `[ ]`
- **Proposed fix:** `[What changes, and its defect ID.]`
- **Severity / priority:** `[ ]`
- **Blocking questions:** `[Numbers from Section 5.6, or "None".]`
- **Status:** `[What has and hasn't been changed, rendered or tested.]`

---

## 1. Report Metadata

| Field | Value |
|---|---|
| **Bug ID** | `[e.g., PROJ-123, linked to Jira]` |
| **Title** | `[Concise, specific: component + symptom + condition]` |
| **Reported By** | `[Name / team / customer / automated monitor]` |
| **Date Reported** | `[YYYY-MM-DD HH:MM TZ]` |
| **Report Owner** | `[Name]` |
| **Assigned Developer** | `[Name]` |
| **Assigned QA** | `[Name]` |
| **Report Status** | ☐ Draft ☐ In Triage ☐ In Progress ☐ In Verification ☐ Resolved ☐ Closed ☐ Won't Fix ☐ Duplicate |

---

## 2. Summary

**One-sentence description:**
`[What is broken, for whom, and under what conditions?]`

**Business / user impact in plain language:**
`[Written so a non-engineer can understand the consequence.]`

---

## 3. Environment

`[Environment (one from the project profile), version or build, OS, browser/device, relevant config or flags]`

---

## 4. Reproduction

### 4.1 Preconditions
`[State required before starting: logged-in role, existing data, settings.]`

### 4.2 Steps to Reproduce
> Number every step. Each step should be a single, unambiguous action.

1. `[Step 1]`
2. `[Step 2]`
3. `[Step 3]`

### 4.3 Expected Result
`[What should happen, referencing the requirement, user story, or spec if available.]`

### 4.4 Actual Result
`[What actually happens, including exact error messages.]`

### 4.5 Reproducibility

**Frequency:** ☐ Always ☐ Intermittent ☐ Once  
**Regression?** ☐ Yes (last good version: ___) ☐ No ☐ Unknown

**Workaround:** `[Describe, or "None"]`

**Evidence:** `[Screenshots, logs, stack trace, or links. Redact secrets and personal data.]`

### 4.6 Attachment Inventory

**Ticket snapshot:** `[YYYY-MM-DD]`  
**Evidence:** local Jira export `[ticket folder]`, not in repo.

| File | Role | Reviewed / unavailable | What it shows |
|---|---|---|---|
| `[ ]` | `[ ]` | `[ ]` | `[ ]` |

---

## 5. Triage & Classification

### 5.1 Severity (technical impact)

| Selected | Level | Definition |
|---|---|---|
| ☐ | **S1 - Critical** | System down, data loss/corruption, security breach, or no workaround for core function  |
| ☐ | **S2 - High** | Major feature broken or severely degraded; workaround is difficult |
| ☐ | **S3 - Medium** | Feature partially impaired; reasonable workaround exists |
| ☐ | **S4 - Low** | Minor defect, cosmetic issue, or edge case with negligible impact |

### 5.2 Priority (business urgency)

| Selected | Level | Target Response | Target Resolution |
|---|---|---|---|
| ☐ | **P0 - Immediate** | `[e.g., 15 min]` | `[e.g., same day / hotfix]` |
| ☐ | **P1 - High** | `[e.g., 4 hrs]` | `[e.g., current sprint]` |
| ☐ | **P2 - Medium** | `[e.g., 2 days]` | `[e.g., next sprint]` |
| ☐ | **P3 - Low** | `[e.g., 1 week]` | `[e.g., backlog]` |

**Rationale for severity/priority choice:** `[Explain, especially if severity and priority differ.]`

### 5.3 Defect Classification

- **Type:** ☐ Functional ☐ UI/UX ☐ Performance ☐ Security ☐ Data integrity ☐ Compatibility ☐ Accessibility ☐ Integration/API ☐ Configuration ☐ Documentation
- **Origin / Injection Phase:** ☐ Requirements ☐ Design ☐ Implementation ☐ Build/Deploy ☐ Third-party ☐ Unknown
- **Security or compliance implication?** ☐ Yes (escalate to Security/Compliance immediately) ☐ No

### 5.4 Impact Assessment

| Dimension | Assessment |
|---|---|
| **Users affected** | `[Count, % of base, or segment]` |
| **Features / services affected** | `[List]` |
| **Data impact** | `[None / read-only exposure / corruption / loss. Describe scope.]` |
| **Financial / SLA / contractual exposure** | `[Describe]` |
| **Regulatory / legal exposure** | `[GDPR, HIPAA, PCI, SOC 2, etc.]` |
| **Reputational risk** | `[Low / Medium / High]` |

### 5.5 Triage Decision

- ☐ Accepted, fix now (hotfix)
- ☐ Accepted, schedule for release: `[version / sprint]`
- ☐ Needs more information (owner: ___ due: ___)
- ☐ Duplicate of: `[ID]`
- ☐ Not a bug / works as designed: `[rationale]`
- ☐ Won't fix / risk accepted: `[rationale and approver]`

### 5.6 Open Questions

| # | Question | For (BA / QA / other) | Blocks part | Options | Answer and source |
|---|---|---|---|---|---|
| 1 | `[ ]` | `[ ]` | `[Part, or "Does not block"]` | `[ ]` | `[Pending]` |

---

## 6. Investigation & Root Cause Analysis

### 6.1 Investigation Notes
`[Hypotheses tested, what was ruled out, tools used, relevant code paths or queries.]`

### 6.2 Root Cause
**Direct (technical) cause:**
`[The specific code, config, or data condition that produced the failure.]`

**Contributing factors:**
- `[e.g., missing input validation, unhandled null, race condition, schema drift]`

**Five Whys** (for S1/S2 issues, or any recurring defect):

1. Why did the failure occur? `[ ]`
2. Why did that happen? `[ ]`
3. Why did that happen? `[ ]`
4. Why did that happen? `[ ]`
5. Why did that happen? `[ ]` → **Systemic root cause:** `[ ]`


---

## 7. Resolution

| Part | What it fixes | Status | Detail |
|---|---|---|---|
| `[A]` | `[ ]` | ☐ Proposed ☐ Implemented ☐ Blocked ☐ Covered | `[Blocking question number, or covering commit and ticket]` |

### 7.1 Fix Description
`[What was changed and why this approach was chosen. Note alternatives considered.]`

| Item | Details |
|---|---|
| **Files / modules changed** | `[list or summary]` |
| **Database / config / infra changes** | `[migrations, flag changes, none]` |
| **Backward compatibility impact** | `[None / describe]` |

### 7.2 Risk Assessment of the Fix

| Question | Answer |
|---|---|
| What else could this change affect? | `[Dependent modules, APIs, consumers]` |
| Risk level of the change | ☐ Low ☐ Medium ☐ High |
| Is a data fix/backfill required for already-affected records? | ☐ Yes: `[plan]` ☐ No |

### 7.3 Interim Mitigation (if applicable)
`[Workaround, feature flag, rate limit, or manual process in place until the fix ships.]`

---

## 8. Verification & Testing

### 8.1 Test Coverage Added or Updated

| Added/Updated | Test Type | Link / Notes |
|---|---|---|
| ☐ | Unit test (fails before fix, passes after) | |
| ☐ | Integration / API test | |
| ☐ | End-to-end / UI test | |
| ☐ | Regression test added to suite | |
| ☐ | Security test | |


### 8.2 Verification Results

| Check | Environment | Result | Verified By | Date |
|---|---|---|---|---|
| Original reproduction steps no longer fail | `[Development environment]` | ☐ Pass ☐ Fail | | |
| Original reproduction steps no longer fail | `[QA environment]` | ☐ Pass ☐ Fail | | |
| Related / adjacent functionality (regression) | `[QA environment]` | ☐ Pass ☐ Fail | | |
| Edge cases and boundary conditions | `[QA environment]` | ☐ Pass ☐ Fail | | |
| Cross-browser / device / platform (if relevant) | `[QA environment]` | ☐ Pass ☐ Fail | | |
| Post-deployment smoke test | `[Production environment]` | ☐ Pass ☐ Fail | | |

### 8.3 Verification Exit Criteria
- ☐ Fix confirmed against original reproduction steps
- ☐ No new defects introduced (regression suite green)
- ☐ CI pipeline passing
- ☐ Reporter or stakeholder confirmed resolution (where applicable)

---

## 9. Release & Rollback

| Item | Details |
|---|---|
| **Release Type** | ☐ Regular release ☐ Hotfix / out-of-band |
| **Deployment Date/Time** | `[YYYY-MM-DD HH:MM TZ]` |
| **Deployed By** | `[Name]` |
| **Rollout Strategy** | ☐ Full ☐ Canary ☐ Phased ☐ Feature-flagged |
| **Rollback Plan** | `[Exact steps and trigger conditions]` |
| **Post-release monitoring** | `[Metrics, dashboards, and alerts watched; duration]` |

---

## 10. Prevention & Follow-up Actions

> Every action needs an owner and a due date. Track these in your issue tracker and link them here.

| # | Action | Type | Owner | Due | Ticket |
|---|---|---|---|---|---|
| 1 | `[e.g., Add input validation to shared library]` | ☐ Prevent ☐ Detect ☐ Mitigate | | | |
| 2 | `[e.g., Add alert on error-rate threshold]` | ☐ Prevent ☐ Detect ☐ Mitigate | | | |
| 3 | `[e.g., Add test case to regression suite]` | ☐ Prevent ☐ Detect ☐ Mitigate | | | |
| 4 | `[e.g., Update runbook / documentation]` | ☐ Prevent ☐ Detect ☐ Mitigate | | | |

**Similar code paths or components audited for the same defect?** ☐ Yes: `[findings]` ☐ No ☐ N/A

---

## 11. Closure Checklist

- ☐ Root cause documented
- ☐ Fix reviewed, merged, and deployed
- ☐ Fix verified in the target environment
- ☐ Regression test added to the automated suite
- ☐ Data remediation completed (if applicable)
- ☐ Communications sent
- ☐ Related tickets linked or closed
