#!/usr/bin/env python3
"""Move the GitHub issue linked to an Orca worktree to "In progress" on its project boards.

Orca runs this as the setup hook in orca.yaml. It never fails the setup: every
problem is printed and the script exits 0.

Usage: orca-issue-in-progress.py [--issue N] [--dry-run]
Needs: gh with the `project` scope.
"""

import argparse
import json
import os
import subprocess

TARGET = "in progress"
# Only move issues forward: a new worktree for a review must not pull a card back.
MOVE_FROM = {None, "backlog", "ready", "todo"}

QUERY = """
query($owner: String!, $repo: String!, $number: Int!) {
  repository(owner: $owner, name: $repo) {
    issue(number: $number) {
      projectItems(first: 20) {
        nodes {
          id
          fieldValueByName(name: "Status") {
            ... on ProjectV2ItemFieldSingleSelectValue { name }
          }
          project {
            id
            title
            field(name: "Status") {
              ... on ProjectV2SingleSelectField { id options { id name } }
            }
          }
        }
      }
    }
  }
}
"""

MUTATION = """
mutation($project: ID!, $item: ID!, $field: ID!, $option: String!) {
  updateProjectV2ItemFieldValue(input: {
    projectId: $project, itemId: $item, fieldId: $field,
    value: {singleSelectOptionId: $option}
  }) { projectV2Item { id } }
}
"""


def run(*cmd):
    done = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if done.returncode:
        raise RuntimeError(done.stderr.strip() or done.stdout.strip())
    return json.loads(done.stdout)


def linked_issue():
    # Outside an Orca terminal, bare `orca` on Linux is the GNOME screen reader.
    cli = os.environ.get("ORCA_CLI_COMMAND") or (
        "orca" if os.environ.get("ORCA_TERMINAL_HANDLE") else "orca-ide"
    )
    return run(cli, "worktree", "current", "--json")["result"]["worktree"]["linkedIssue"]


def graphql(query, **variables):
    args = ["gh", "api", "graphql", "-f", f"query={query}"]
    for name, value in variables.items():
        args += ["-F" if isinstance(value, int) else "-f", f"{name}={value}"]
    return run(*args)["data"]


def move(number, dry_run):
    repo = run("gh", "repo", "view", "--json", "owner,name")
    issue = graphql(QUERY, owner=repo["owner"]["login"], repo=repo["name"], number=number)
    items = issue["repository"]["issue"]["projectItems"]["nodes"]
    if not items:
        print(f"Issue #{number} is not on a project board.")
    for item in items:
        project = item["project"]
        board = f'issue #{number} on "{project["title"]}"'
        status = (item["fieldValueByName"] or {}).get("name")
        field = project["field"] or {}
        option = next(
            (o for o in field.get("options", []) if o["name"].lower() == TARGET), None
        )
        if option is None:
            print(f'Skipped {board}: no "In progress" status.')
        elif (status and status.lower()) not in MOVE_FROM:
            print(f"Left {board} at {status}.")
        elif dry_run:
            print(f"Would move {board} from {status} to {option['name']}.")
        else:
            graphql(
                MUTATION,
                project=project["id"],
                item=item["id"],
                field=field["id"],
                option=option["id"],
            )
            print(f"Moved {board} from {status} to {option['name']}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--issue", type=int, help="issue number (default: the worktree's)")
    parser.add_argument("--dry-run", action="store_true", help="report, change nothing")
    args = parser.parse_args()
    try:
        number = args.issue or linked_issue()
        if not number:
            print("No GitHub issue is linked to this worktree.")
            return
        move(number, args.dry_run)
    except Exception as error:  # a board update must never block worktree setup
        print(f"Could not move the issue to In progress: {error}")
        if "scope" in str(error).lower():
            print("Give the gh token the `project` scope, then run this script again.")


if __name__ == "__main__":
    main()
