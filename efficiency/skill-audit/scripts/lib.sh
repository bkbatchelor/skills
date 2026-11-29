# Shared helpers for the skill-audit check scripts. Source it, don't run it:
#   . "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/lib.sh"
# Sets: repo, me. Defines: usage_err, all_skill_paths, skill_matches,
# resolve_skills, scan_copy (needs scan_root, which the caller creates and cleans up).

# Audit the repo you run from, so a symlinked install (.claude/skills/...) works.
# Fall back to this file's own location when not inside a git repo.
repo=$(git rev-parse --show-toplevel 2>/dev/null || { cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../../.." && pwd; })
me="efficiency/skill-audit/scripts/$(basename "$0")"

usage_err() { echo "error: $*" >&2; echo "try: $me --help" >&2; exit 2; }

# Every skill folder in the repo, relative to it, skipping dot folders and node_modules.
all_skill_paths() {
  (cd "$repo" && find . -name SKILL.md -not -path './.*/*' -not -path '*/node_modules/*' \
    | sed 's|^\./||; s|/SKILL.md$||' | sort)
}

# Skill folders matching one argument: a path to a skill (printed as given) or a
# folder name found anywhere in the repo. Prints zero, one or several paths.
skill_matches() {  # <name or path>
  local s=${1%/}
  if [ -f "$repo/$s/SKILL.md" ]; then
    echo "$s"
  else
    (cd "$repo" && find . -type d -name "$(basename "$s")" -not -path './.*/*' \
      -not -path '*/node_modules/*' -exec test -f '{}/SKILL.md' ';' -print | sed 's|^\./||')
  fi
}

# Fill the global `paths` from `all` (0/1) and the `skills` array; stop with a
# usage error on a name that matches nothing or more than one skill.
resolve_skills() {
  local s hit
  paths=()
  if [ "$all" = 1 ]; then
    [ ${#skills[@]} -eq 0 ] || usage_err "--all cannot be combined with skill names"
    mapfile -t paths < <(all_skill_paths)
  else
    [ ${#skills[@]} -gt 0 ] || usage_err "give at least one skill, or --all"
    for s in "${skills[@]}"; do
      mapfile -t hit < <(skill_matches "$s")
      case ${#hit[@]} in
        0) usage_err "no skill named or at '$s'" ;;
        1) paths+=("${hit[0]}") ;;
        *) usage_err "'$s' is ambiguous: ${hit[*]}" ;;
      esac
    done
  fi
  [ ${#paths[@]} -gt 0 ] || usage_err "no skills found"
}

# skillevaluator has no exclude option, so scan a filtered copy of the skill: no
# README files (they are for people, not the agent) and no local build or test
# output such as node_modules, which git ignores and the agent never reads.
scan_copy() {  # <skill path> -> prints the path of the copy
  local dest; dest=$(mktemp -d -p "$scan_root")/$(basename "$1")
  rsync -a --exclude='README*' --exclude='readme*' --exclude='node_modules' \
    --exclude='.pytest_cache' --exclude='__pycache__' "$repo/$1/" "$dest/"
  echo "$dest"
}
