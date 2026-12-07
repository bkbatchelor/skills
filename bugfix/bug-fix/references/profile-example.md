# Bug skills profile: orders-service (made-up example)

## Folders

```yaml
ticket_folders:
  open: .jira/bugs/
  resolved: .jira/resolved/
report_folder: docs/bug-reports/
```

## Repositories

```yaml
related:
  - path: ../orders-config
    purpose: pricing and message settings
    read_only: true
    graph: graphify-out/graph.json
```

## Branches

```yaml
protected: [main, develop, "release/*"]
fix_branch: fix/<key>-<slug>
```

## Writable paths

```yaml
bug_fix:
  orders-service: [src/, tests/, docs/specs/, docs/backlog.md, docs/bugfix-log.md, CHANGELOG.md]
```

## Commands

```yaml
preflight: [scripts/check_env.sh]
test:
  one: pytest tests/<file> -k <name>
  all: pytest
verify: [scripts/check_templates.sh]
```

## Data path

Trace in this order and cite `file:line` at each step: checkout form, API request model (`src/api/`), price calculation (`src/pricing/`), settings in `orders-config`, confirmation email template.

## Project records

```yaml
backlog: "docs/backlog.md, one table row per ID"
bugfix_log: "docs/bugfix-log.md, one row: date, slug, ID, scan done, spec updated"
changelog: "CHANGELOG.md, '[Bugfix] <ID>: summary' under Unreleased"
spec_folder: docs/specs/
```

## IDs and names

```yaml
defect_id: Jira key, for example PROJ-123
test_name: "test_<area>_<symptom>, with the Jira key in the docstring"
commit_message: "<KEY>: <summary>"
handoff_folder: out/
```

## Environments

```yaml
all: [Local, Test, Production]
development: Local
qa: Test
production: Production
```

## Delivery types

```yaml
- Service release
- Settings change
```

## Domain checks

Collect the order type, country and currency from each ticket. QA retest checklist: the confirmation email and the order page show the same total.
