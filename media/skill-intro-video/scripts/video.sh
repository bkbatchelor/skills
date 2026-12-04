#!/usr/bin/env bash
# Exact, repeatable steps for a skill introduction video.
#   video.sh new <skill-name> [repo-url]  create a video folder (never overwrites); prints its path
#   video.sh render <folder>              voice, check, render, verify (keeps older renders)
#   video.sh sheet <folder>               contact sheet of 12 frames; prints its path
#   video.sh shrink <folder>              copy under 10 MB for GitHub; prints its path
# <folder> is the "video" folder that `new` printed.
set -euo pipefail

here=$(dirname "$(realpath "${BASH_SOURCE[0]}")")
template=$here/../references/template
base=${SKILL_VIDEO_DIR:-$HOME/.ai_videos}
max_bytes=${SKILL_VIDEO_MAX_BYTES:-10000000}

die() { echo "FAIL: $*" >&2; exit 1; }
need() { command -v "$1" >/dev/null || die "$1 is not installed"; }
explainroo() { npx --yes "explainroo@${EXPLAINROO_VERSION:-0.6.2}" "$@"; }

# Move an existing file aside as name.prev-N.ext so nothing is overwritten.
keep() {
  [[ -e $1 ]] || return 0
  local n=1
  while [[ -e ${1%.*}.prev-$n.${1##*.} ]]; do n=$((n + 1)); done
  mv "$1" "${1%.*}.prev-$n.${1##*.}"
}

new() {
  local name=${1:-} url=${2:-} dir n=2
  [[ $name =~ ^[a-z0-9][a-z0-9-]*$ ]] || die "skill name must be lowercase letters, digits and dashes"
  [[ $url =~ ^[A-Za-z0-9._/-]*$ ]] || die "repo URL must look like host/owner/repo"
  mkdir -p "$base"
  dir=$base/$name
  while ! mkdir "$dir" 2>/dev/null; do
    [[ -e $dir ]] || die "cannot create $dir"
    dir=$base/$name-v$n; n=$((n + 1))
  done
  cp -r "$template" "$dir/video"
  sed -i "s|SKILL-NAME|$name|g" "$dir/video/script.md" "$dir/video/scenes.js" "$dir/video/video.json"
  [[ -z $url ]] || sed -i "s|REPO-URL|$url|g" "$dir/video/scenes.js"
  echo "$dir/video"
}

render() {
  need npx
  # Placeholders left in the narration or title would be spoken or shown.
  if grep -nE 'SKILL-NAME|REPO-URL|EXAMPLE REQUEST|QUESTION THE VIEWER' \
    "$1/script.md" "$1/scenes.js" "$1/video.json" >&2; then
    die "replace the placeholders listed above"
  fi
  keep "$1/out/video.mp4"
  local step
  for step in voice check render verify; do explainroo "$step" "$1"; done
}

duration() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }

sheet() {
  need ffmpeg; need ffprobe; need magick
  local in=$1/out/video.mp4 tmp i t d
  [[ -f $in ]] || die "$in not found; run render first"
  d=$(duration "$in")
  tmp=$(mktemp -d)
  for i in $(seq 0 11); do
    t=$(awk -v d="$d" -v i="$i" 'BEGIN { printf "%.2f", d * (i + 0.5) / 12 }')
    ffmpeg -nostdin -loglevel error -ss "$t" -i "$in" -frames:v 1 -vf scale=640:-1 "$tmp/$(printf %02d "$i").png"
  done
  magick montage "$tmp"/*.png -tile 3x -geometry +4+4 "$1/out/sheet.png"
  rm -rf "$tmp"
  echo "$1/out/sheet.png"
}

shrink() {
  need ffmpeg
  local in=$1/out/video.mp4 out=$1/out/intro-github.mp4 crf
  [[ -f $in ]] || die "$in not found; run render first"
  keep "$out"
  for crf in 26 30 34; do
    ffmpeg -nostdin -loglevel error -y -i "$in" -c:v libx264 -preset slow -crf "$crf" -pix_fmt yuv420p \
      -c:a aac -b:a 128k -movflags +faststart "$out"
    if (($(stat -c %s "$out") < max_bytes)); then echo "$out"; return; fi
  done
  rm -f "$out"
  die "still over $max_bytes bytes at CRF 34; shorten the video"
}

cmd=${1:-}
[[ $# -ge 2 ]] || die "usage: video.sh new|render|sheet|shrink <name or folder>"
shift
case $cmd in
  new) new "$@" ;;
  render | sheet | shrink) [[ -d $1 ]] || die "$1 is not a folder"; "$cmd" "$(realpath "$1")" ;;
  *) die "unknown command: $cmd" ;;
esac
