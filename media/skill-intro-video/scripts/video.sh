#!/usr/bin/env bash
# Exact, repeatable steps for a skill introduction video (Playwright + Kokoro ONNX).
#   video.sh new <skill-name> [repo-url]  create a video folder (never overwrites); prints its path
#   video.sh estimate <folder>            estimate word count and duration from script.md
#   video.sh render <folder>              synthesize audio + render 1080p MP4 + sheet + SRT/VTT
#   video.sh sheet <folder>               contact sheet of scene frames; prints its path
#   video.sh shrink <folder>              copy under 10 MB for GitHub; prints its path
#   video.sh logo <folder> <image>        optional round badge in lower right; prints the paths
#   video.sh default-logo <folder>        optional round badge with the default neon logo
# <folder> is the "video" folder that `new` printed.
set -euo pipefail

here=$(dirname "$(realpath "${BASH_SOURCE[0]}")")
template=$here/../references/template
base=${SKILL_VIDEO_DIR:-$HOME/.ai_videos}
runtime=${SKILL_VIDEO_RUNTIME:-$HOME/.cache/skill-intro-video}
max_bytes=${SKILL_VIDEO_MAX_BYTES:-10000000}

KOKORO_MODEL_URL="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
KOKORO_VOICES_URL="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"

die() { echo "FAIL: $*" >&2; exit 1; }
need() { command -v "$1" >/dev/null || die "$1 is not installed"; }

# Move an existing file aside as name.prev-N.ext so nothing is overwritten.
keep() {
  [[ -e $1 ]] || return 0
  local n=1
  while [[ -e ${1%.*}.prev-$n.${1##*.} ]]; do n=$((n + 1)); done
  mv "$1" "${1%.*}.prev-$n.${1##*.}"
}

ensure_runtime() {
  local venv=$runtime/.venv
  local models=$runtime/models
  mkdir -p "$runtime" "$models"

  if [[ ! -x $venv/bin/python ]]; then
    if command -v uv >/dev/null; then
      uv venv "$venv" --python 3.12 >/dev/null
      uv pip install --python "$venv/bin/python" kokoro-onnx soundfile numpy pillow playwright >/dev/null
    else
      need python3
      python3 -m venv "$venv"
      "$venv/bin/pip" install -q kokoro-onnx soundfile numpy pillow playwright
    fi
  fi

  local seed_models=$HOME/.ai_videos/docs-curator-neon/models
  if [[ ! -f $models/kokoro-v1.0.onnx ]]; then
    if [[ -f $seed_models/kokoro-v1.0.onnx ]]; then
      cp "$seed_models/kokoro-v1.0.onnx" "$models/kokoro-v1.0.onnx"
    else
      need curl
      curl -fL "$KOKORO_MODEL_URL" -o "$models/kokoro-v1.0.onnx"
    fi
  fi
  if [[ ! -f $models/voices-v1.0.bin ]]; then
    if [[ -f $seed_models/voices-v1.0.bin ]]; then
      cp "$seed_models/voices-v1.0.bin" "$models/voices-v1.0.bin"
    else
      need curl
      curl -fL "$KOKORO_VOICES_URL" -o "$models/voices-v1.0.bin"
    fi
  fi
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
  mkdir -p "$dir/video/assets" "$dir/video/audio" "$dir/video/out"
  cp "$template/script.md" "$template/scenes.html" "$template/theme.css" "$dir/video/"
  cp "$template/logo.png" "$dir/video/assets/logo.png"
  sed -i "s|SKILL-NAME|$name|g" "$dir/video/script.md" "$dir/video/scenes.html"
  [[ -z $url ]] || sed -i "s|REPO-URL|$url|g" "$dir/video/scenes.html"
  echo "$dir/video"
}

estimate() {
  need python3
  python3 "$here/build_audio.py" "$1" --estimate
}

render() {
  need ffmpeg; need flock
  if grep -nE 'SKILL-NAME|REPO-URL|EXAMPLE REQUEST|QUESTION THE VIEWER' \
    "$1/script.md" "$1/scenes.html" >&2; then
    die "replace the placeholders listed above"
  fi
  ensure_runtime
  keep "$1/out/video.mp4"
  "$runtime/.venv/bin/python" "$here/build_audio.py" "$1" --models-dir "$runtime/models"
  "$runtime/.venv/bin/python" "$here/render_video.py" "$1"
}

duration() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }

sheet() {
  if [[ -f $1/audio/timeline.json && -f $1/scenes.html ]]; then
    ensure_runtime
    "$runtime/.venv/bin/python" "$here/render_video.py" "$1" --sheet-only >/dev/null
    echo "$1/out/sheet.png"
    return
  fi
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
  need ffmpeg; need flock
  local in=$1/out/video.mp4 out=$1/out/intro-github.mp4 crf
  [[ -f $in ]] || die "$in not found; run render first"
  keep "$out"
  for crf in 26 30 34; do
    flock /tmp/explainroo.lock ffmpeg -nostdin -loglevel error -y -i "$in" \
      -c:v libx264 -preset slow -crf "$crf" -pix_fmt yuv420p \
      -c:a aac -b:a 128k -movflags +faststart "$out"
    if (($(stat -c %s "$out") < max_bytes)); then echo "$out"; return; fi
  done
  rm -f "$out"
  die "still over $max_bytes bytes at CRF 34; shorten the video"
}

# Optional: stamp a round badge (cyan ring) in the lower right. Off by default.
badge() { # badge <in> <out> <image> <crf> <audio-args...>
  local in=$1 out=$2 img=$3 crf=$4 h t b m i
  shift 4
  h=$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of csv=p=0 "$in")
  t=$(((h * 120 + 540) / 1080)); b=$(((h * 2 + 540) / 1080)); m=$(((h * 32 + 540) / 1080))
  ((b >= 1)) || b=1
  i=$((t - 2 * b))
  flock /tmp/explainroo.lock ffmpeg -nostdin -loglevel error -y -i "$in" -loop 1 -i "$img" -filter_complex "
    [1:v]scale=$i:$i,format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(lt(hypot(X-$i/2,Y-$i/2),$i/2),255,0)'[logo];
    color=c=0x22d3ee:s=${t}x$t,format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(lt(hypot(X-$t/2,Y-$t/2),$t/2),255,0)'[ring];
    [ring][logo]overlay=$b:$b[badge];
    [0:v][badge]overlay=W-w-$m:H-h-$m:shortest=1[v]" \
    -map '[v]' -map '0:a?' -c:v libx264 -preset slow -crf "$crf" -pix_fmt yuv420p "$@" -movflags +faststart "$out"
}

corner_check() {
  local in=$1 d h t i tmp
  d=$(duration "$in")
  h=$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of csv=p=0 "$in")
  t=$(((h * 120 + 540) / 1080 + (h * 32 + 540) / 1080 + 8))
  tmp=$(mktemp -d)
  for i in $(seq 0 23); do
    ffmpeg -nostdin -loglevel error -ss "$(awk -v d="$d" -v i="$i" 'BEGIN { printf "%.2f", d * (i + 0.5) / 24 }')" \
      -i "$in" -frames:v 1 -vf "crop=$t:$t:iw-$t:ih-$t,format=gray" "$tmp/$i.png"
    if (($(magick "$tmp/$i.png" -format '%[fx:standard_deviation>0.06?1:0]' info:))); then
      echo "WARN: the badge corner is busy at about $(awk -v d="$d" -v i="$i" 'BEGIN { printf "%.0f", d * (i + 0.5) / 24 }')s; check that no text is covered" >&2
    fi
  done
  rm -rf "$tmp"
}

logo() {
  need ffmpeg; need ffprobe; need magick; need flock
  local in=$1/out/video.mp4 img=${2:-} crf
  [[ -n $img ]] || die "usage: video.sh logo <folder> <image>  (or default-logo <folder>)"
  [[ -f $in ]] || die "$in not found; run render first"
  [[ -f $img ]] || die "$img not found"
  keep "$1/out/video-logo.mp4"
  badge "$in" "$1/out/video-logo.mp4" "$img" 18 -c:a copy
  echo "$1/out/video-logo.mp4"
  if [[ -f $1/out/intro-github.mp4 ]]; then
    local out=$1/out/intro-github-logo.mp4
    keep "$out"
    for crf in 26 30 34; do
      badge "$1/out/intro-github.mp4" "$out" "$img" "$crf" -c:a copy
      if (($(stat -c %s "$out") < max_bytes)); then echo "$out"; break; fi
    done
    [[ -f $out ]] && (($(stat -c %s "$out") < max_bytes)) || { rm -f "$out"; die "still over $max_bytes bytes at CRF 34; shorten the video"; }
  fi
  corner_check "$in"
}

default-logo() { logo "$1" "$template/logo.png"; }

cmd=${1:-}
[[ $# -ge 2 ]] || die "usage: video.sh new|estimate|render|sheet|shrink|logo|default-logo <name or folder>"
shift
case $cmd in
  new) new "$@" ;;
  estimate | render | sheet | shrink | logo | default-logo)
    [[ -d $1 ]] || die "$1 is not a folder"
    folder=$(realpath "$1"); shift
    "$cmd" "$folder" "$@" ;;
  *) die "unknown command: $cmd" ;;
esac
