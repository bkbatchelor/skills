#!/usr/bin/env python3
"""Validate .claude-plugin/marketplace.json against the repository's skills.

Zero-dependency Python 3 validator checking:
  1. Valid JSON and required top-level / per-plugin fields
  2. Every declared skill path exists and contains a SKILL.md
  3. Every mapped SKILL.md has YAML frontmatter `name` matching its directory basename
  4. Zero duplicate skill ownership across (or within) plugins
  5. 100% repository skill coverage (no unmapped SKILL.md files)
  6. Valid, non-self, acyclic plugin `dependencies`
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def parse_frontmatter_name(skill_md: Path) -> str | None:
    """Extract the top-level `name` value from YAML frontmatter without external deps."""
    try:
        text = skill_md.read_text(encoding="utf-8")
    except OSError:
        return None

    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None

    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            end_idx = idx
            break

    if end_idx is None:
        return None

    for line in lines[1:end_idx]:
        # Only inspect top-level (non-indented) keys.
        if not line or line[0].isspace() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            continue
        key, raw_value = line.split(":", 1)
        if key.strip() != "name":
            continue
        value = raw_value.strip()
        if not value:
            return None
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1].strip()
        else:
            # Strip trailing inline comment if present.
            if " #" in value:
                value = value.split(" #", 1)[0].strip()
        return value or None

    return None


def discover_repo_skills(repo_root: Path) -> set[str]:
    """Return canonical POSIX relative paths (e.g. 'docs/code-graph') for all SKILL.md dirs."""
    skills: set[str] = set()
    for skill_md in repo_root.rglob("SKILL.md"):
        rel_parts = skill_md.relative_to(repo_root).parts
        if any(part == ".git" for part in rel_parts):
            continue
        skill_dir = skill_md.parent.relative_to(repo_root).as_posix()
        skills.add(skill_dir)
    return skills


def detect_dependency_cycles(dep_graph: dict[str, list[str]]) -> list[list[str]]:
    """Return a list of dependency cycles found via 3-color DFS."""
    # 0 = unvisited, 1 = visiting, 2 = visited
    state: dict[str, int] = {node: 0 for node in dep_graph}
    stack: list[str] = []
    cycles: list[list[str]] = []

    def dfs(node: str) -> None:
        state[node] = 1
        stack.append(node)
        for neighbor in dep_graph.get(node, []):
            if neighbor not in state:
                continue
            if state[neighbor] == 1:
                cycle_start = stack.index(neighbor)
                cycles.append(stack[cycle_start:] + [neighbor])
            elif state[neighbor] == 0:
                dfs(neighbor)
        stack.pop()
        state[node] = 2

    for node in dep_graph:
        if state[node] == 0:
            dfs(node)

    return cycles


def validate_marketplace(repo_root: Path) -> int:
    manifest_path = repo_root / ".claude-plugin" / "marketplace.json"
    errors: list[str] = []

    if not manifest_path.is_file():
        print(f"ERROR: Missing marketplace manifest: {manifest_path}", file=sys.stderr)
        return 1

    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"ERROR: Invalid JSON in {manifest_path}: {exc}", file=sys.stderr)
        return 1

    if not isinstance(data, dict):
        print("ERROR: Marketplace manifest root must be a JSON object.", file=sys.stderr)
        return 1

    # 1. Top-level required fields
    if not isinstance(data.get("name"), str) or not data["name"].strip():
        errors.append("Top-level field 'name' must be a non-empty string.")

    owner = data.get("owner")
    if not isinstance(owner, dict) or not isinstance(owner.get("name"), str) or not owner["name"].strip():
        errors.append("Top-level field 'owner.name' must be a non-empty string.")

    metadata = data.get("metadata")
    if (
        not isinstance(metadata, dict)
        or not isinstance(metadata.get("description"), str)
        or not metadata["description"].strip()
    ):
        errors.append("Top-level field 'metadata.description' must be a non-empty string.")

    plugins = data.get("plugins")
    if not isinstance(plugins, list) or not plugins:
        errors.append("Top-level field 'plugins' must be a non-empty list.")
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    # Counters for summary output
    broken_paths = 0
    frontmatter_mismatches = 0
    duplicate_skills = 0
    dependency_cycles = 0

    plugin_names: set[str] = set()
    dep_graph: dict[str, list[str]] = {}
    skill_owners: dict[str, list[str]] = {}
    mapped_skills: set[str] = set()

    # 2. Per-plugin validation
    for idx, plugin in enumerate(plugins):
        label = f"plugins[{idx}]"
        if not isinstance(plugin, dict):
            errors.append(f"{label}: entry must be a JSON object.")
            continue

        pname = plugin.get("name")
        if not isinstance(pname, str) or not pname.strip():
            errors.append(f"{label}: 'name' must be a non-empty string.")
            pname = label
        else:
            if pname in plugin_names:
                errors.append(f"Plugin '{pname}': duplicate plugin name.")
            plugin_names.add(pname)
            label = f"plugin '{pname}'"

        for req_str_field in ("description", "version", "source"):
            val = plugin.get(req_str_field)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"{label}: '{req_str_field}' must be a non-empty string.")

        if not isinstance(plugin.get("strict"), bool):
            errors.append(f"{label}: 'strict' must be a boolean.")

        deps = plugin.get("dependencies", [])
        if "dependencies" in plugin:
            if not isinstance(deps, list) or not all(
                isinstance(d, str) and d.strip() for d in deps
            ):
                errors.append(f"{label}: 'dependencies' must be a list of non-empty strings.")
                deps = []
            elif len(set(deps)) != len(deps):
                errors.append(f"{label}: 'dependencies' contains duplicate entries.")
        dep_graph[pname] = list(deps)

        skills = plugin.get("skills")
        if not isinstance(skills, list) or not skills:
            errors.append(f"{label}: 'skills' must be a non-empty list of skill paths.")
            continue

        for s_idx, raw_skill_path in enumerate(skills):
            if not isinstance(raw_skill_path, str) or not raw_skill_path.strip():
                errors.append(f"{label}: skills[{s_idx}] must be a non-empty string.")
                broken_paths += 1
                continue

            resolved = (repo_root / raw_skill_path).resolve()
            try:
                rel_skill_dir = resolved.relative_to(repo_root.resolve()).as_posix()
            except ValueError:
                errors.append(
                    f"{label}: skill path '{raw_skill_path}' escapes repository root."
                )
                broken_paths += 1
                continue

            skill_owners.setdefault(rel_skill_dir, []).append(pname)
            mapped_skills.add(rel_skill_dir)

            if not resolved.is_dir():
                errors.append(
                    f"{label}: skill directory does not exist: '{raw_skill_path}'."
                )
                broken_paths += 1
                continue

            skill_md = resolved / "SKILL.md"
            if not skill_md.is_file():
                errors.append(
                    f"{label}: missing SKILL.md in skill directory '{raw_skill_path}'."
                )
                broken_paths += 1
                continue

            fm_name = parse_frontmatter_name(skill_md)
            dir_basename = resolved.name
            if fm_name is None:
                errors.append(
                    f"{label}: '{rel_skill_dir}/SKILL.md' is missing YAML frontmatter 'name'."
                )
                frontmatter_mismatches += 1
            elif fm_name != dir_basename:
                errors.append(
                    f"{label}: '{rel_skill_dir}/SKILL.md' frontmatter name '{fm_name}' "
                    f"does not match directory basename '{dir_basename}'."
                )
                frontmatter_mismatches += 1

    # 3. Duplicate ownership check
    for skill_dir, owners in sorted(skill_owners.items()):
        if len(owners) > 1:
            duplicate_skills += 1
            errors.append(
                f"Duplicate skill ownership: '{skill_dir}' appears in multiple entries: {', '.join(owners)}."
            )

    # 4. 100% repo skill coverage check
    repo_skills = discover_repo_skills(repo_root)
    unmapped_skills = sorted(repo_skills - mapped_skills)
    for skill_dir in unmapped_skills:
        errors.append(f"Unmapped skill in repository: '{skill_dir}' is not assigned to any plugin.")

    # 5. Dependency existence, self-dependency, and cycle checks
    for pname, deps in dep_graph.items():
        for dep in deps:
            if dep == pname:
                errors.append(f"Plugin '{pname}': self-dependency is not allowed.")
            elif dep not in plugin_names:
                errors.append(
                    f"Plugin '{pname}': dependency '{dep}' does not match any defined plugin."
                )

    cycles = detect_dependency_cycles(dep_graph)
    dependency_cycles = len(cycles)
    for cycle in cycles:
        errors.append(f"Dependency cycle detected: {' -> '.join(cycle)}.")

    if errors:
        print(f"Marketplace validation FAILED with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"Marketplace validation PASSED: "
        f"{len(plugins)} plugins, "
        f"{len(mapped_skills)} skills mapped, "
        f"{duplicate_skills} duplicates, "
        f"{len(unmapped_skills)} unmapped skills, "
        f"{broken_paths} broken paths, "
        f"{frontmatter_mismatches} frontmatter mismatches, "
        f"{dependency_cycles} dependency cycles, "
        f"0 errors."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate .claude-plugin/marketplace.json against repository skills."
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Path to the repository root (defaults to parent of scripts/).",
    )
    args = parser.parse_args()
    return validate_marketplace(args.repo_root.resolve())


if __name__ == "__main__":
    sys.exit(main())
