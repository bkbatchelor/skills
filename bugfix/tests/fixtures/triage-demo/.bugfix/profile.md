# Bug skills profile: demo-shop (made up)

## Folders

```yaml
ticket_folders:
  open: .jira/bugs/
  resolved: .jira/resolved/
report_folder: docs/bug-reports/
```

## Repositories

```yaml
related: none
```

## Data path

Trace in this order and cite `file:line` at each step: price calculation (`src/pricing/`), confirmation email (`src/email/`).

## Project records

```yaml
backlog: none
bugfix_log: none
changelog: none
spec_folder: docs/specs/
```

## IDs and names

```yaml
defect_id: Jira key
test_name: "test_<area>_<symptom>"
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
```

## Domain checks

none
