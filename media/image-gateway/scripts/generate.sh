#!/usr/bin/env bash
# Generate or edit images through OpenRouter (default) or Google's Gemini API.
#
# Usage: generate.sh [options] "prompt"
#
#   -m, --model ID          model (default: the provider's MODEL in config.env)
#   -o, --out PATH          output directory, or a file path ending in an image
#                           extension (default: IMAGE_GATEWAY_OUT_DIR)
#   -n, --name NAME         base filename without extension (default: timestamp-slug)
#   -i, --input FILE|URL    reference image to edit or follow; repeatable (max 14)
#   -a, --aspect RATIO      1:1 2:3 3:2 3:4 4:3 4:5 5:4 9:16 16:9 21:9 1:4 4:1 1:8 8:1
#   -r, --resolution SIZE   1K, 2K or 4K (512 on gemini-3.1-flash-image only)
#   -c, --count N           number of images; one request per image (default 1)
#   -f, --format FMT        png | jpeg (OpenRouter returns png; Gemini defaults to jpeg;
#                           a .png/.jpg -o path implies the format)
#   -x, --extra JSON        JSON object merged into the request body
#       --no-fallback       fail instead of switching to the fallback model
#       --dry-run           print the request body (base64 truncated) and exit
#   -h, --help
#
# Provider: IMAGE_GATEWAY_PROVIDER=openrouter (default) or gemini, in config.env.
# Prints one JSON line to stdout: {"files":[...],"model":...,"cost_usd":...,...}
# Progress and errors go to stderr. Exit code is non-zero on failure.

set -euo pipefail

SKILL_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)

die() { printf 'image-gateway: %s\n' "$*" >&2; exit 1; }
say() { printf 'image-gateway: %s\n' "$*" >&2; }
expand() { local p=$1; [[ $p == "~"* ]] && p="$HOME${p:1}"; printf '%s' "$p"; }

for cmd in curl jq base64; do
  command -v "$cmd" >/dev/null || die "missing required command: $cmd"
done

# Saved preferences. Environment variables already set win over the file.
conf_has() { [[ -f $SKILL_DIR/config.env ]] && grep -q "^[[:space:]]*$1=" "$SKILL_DIR/config.env"; }
read_conf() {  # read_conf KEY -> value from config.env, or empty
  [[ -f $SKILL_DIR/config.env ]] || return 0
  sed -n "s/^[[:space:]]*$1=//p" "$SKILL_DIR/config.env" | tail -n1 | sed -e 's/^["'\'']//' -e 's/["'\'']$//'
}
PROVIDER=${IMAGE_GATEWAY_PROVIDER:-$(read_conf IMAGE_GATEWAY_PROVIDER)}
PROVIDER=$(tr '[:upper:]' '[:lower:]' <<<"${PROVIDER:-openrouter}")
case "$PROVIDER" in openrouter|gemini) ;; *) die "IMAGE_GATEWAY_PROVIDER must be openrouter or gemini, not '$PROVIDER'" ;; esac
P_UP=$(tr '[:lower:]' '[:upper:]' <<<"$PROVIDER")

# setting NAME: IMAGE_GATEWAY_NAME in the environment, then IMAGE_GATEWAY_<PROVIDER>_NAME
# (environment, then config.env), then an unprefixed IMAGE_GATEWAY_NAME in config.env.
# An empty value counts as set, so an empty FALLBACK_MODEL disables the fallback.
setting() {
  local u="IMAGE_GATEWAY_$1" p="IMAGE_GATEWAY_${P_UP}_$1"
  if [[ -n ${!u+x} ]]; then printf '%s' "${!u}"; return; fi
  if [[ -n ${!p+x} ]]; then printf '%s' "${!p}"; return; fi
  if conf_has "$p"; then read_conf "$p"; return; fi
  read_conf "$u"
}
MODEL=$(setting MODEL)
FALLBACK=$(setting FALLBACK_MODEL)
ENV_FILE=$(setting ENV_FILE)
OUT=$(setting OUT_DIR)
ZDR=$(setting ZDR)
if [[ $PROVIDER == openrouter ]]; then
  API_URL=${IMAGE_GATEWAY_API_URL:-https://openrouter.ai/api/v1/chat/completions}
  KEY_VAR=OPENROUTER_API_KEY KEY_URL=https://openrouter.ai/settings/keys API_NAME=OpenRouter
else
  API_URL=${IMAGE_GATEWAY_API_URL:-https://generativelanguage.googleapis.com/v1beta/interactions}
  KEY_VAR=GEMINI_API_KEY KEY_URL=https://aistudio.google.com/apikey API_NAME="Gemini API"
fi
MODEL_FROM_FLAG=0

NAME="" PROMPT="" DRY_RUN=0 EXTRA="{}" COUNT=1 ASPECT="" SIZE="" FORMAT=""
INPUTS=()

while (($#)); do
  case "$1" in
    -m|--model)      MODEL=$2; MODEL_FROM_FLAG=1; shift 2 ;;
    -o|--out)        OUT=$2; shift 2 ;;
    -n|--name)       NAME=$2; shift 2 ;;
    -i|--input)      INPUTS+=("$2"); shift 2 ;;
    -a|--aspect)     ASPECT=$2; shift 2 ;;
    -r|--resolution) SIZE=$(tr '[:lower:]' '[:upper:]' <<<"$2"); shift 2 ;;  # API rejects "2k"
    -c|--count)      COUNT=$2; shift 2 ;;
    -f|--format)     FORMAT=$2; shift 2 ;;
    -x|--extra)      EXTRA=$2; shift 2 ;;
    --no-fallback)   FALLBACK=""; shift ;;
    --dry-run)       DRY_RUN=1; shift ;;
    -h|--help)       sed -n '2,24p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    --)              shift; PROMPT="$*"; break ;;
    -*)              die "unknown option: $1 (see --help)" ;;
    *)               PROMPT=${PROMPT:+$PROMPT }$1; shift ;;
  esac
done

[[ -n $PROMPT ]] || die "a prompt is required (see --help)"
[[ -n $MODEL ]] || die "no model: set IMAGE_GATEWAY_${P_UP}_MODEL in $SKILL_DIR/config.env or pass -m"
[[ $COUNT =~ ^[1-9][0-9]*$ ]] || die "--count must be a positive integer"
((${#INPUTS[@]} <= 14)) || die "at most 14 reference images"
case "$FORMAT" in ""|png|jpeg) ;; jpg) FORMAT=jpeg ;; *) die "--format must be png or jpeg" ;; esac
[[ -n $OUT ]] || OUT=.
OUT=$(expand "$OUT")
# Honor a .png/.jpg output path when no format was given.
if [[ -z $FORMAT ]]; then
  case "$OUT" in *.png) FORMAT=png ;; *.jpg|*.jpeg) FORMAT=jpeg ;; esac
fi
[[ $OUT =~ \.webp$ ]] && die "outputs are png or jpeg only; use a .png or .jpg path"
echo "$EXTRA" | jq -e 'type == "object"' >/dev/null 2>&1 || die "--extra must be a JSON object"

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# Input: the prompt, then each reference image as inline base64. URLs are
# downloaded first, because neither API fetches arbitrary URLs for us.
# input.json is kept in Gemini's block shape and converted for OpenRouter.
jq -n --arg t "$PROMPT" '[{type: "text", text: $t}]' > "$TMP/input.json"
for idx in "${!INPUTS[@]}"; do
  ref=${INPUTS[$idx]}
  if [[ $ref =~ ^https?:// ]]; then
    curl -sSfL --max-time 60 -o "$TMP/dl$idx" "$ref" || die "could not download: $ref"
    ref="$TMP/dl$idx"
  else
    ref=$(expand "$ref")
    [[ -f $ref ]] || die "input image not found: $ref"
  fi
  mime=$(file -b --mime-type "$ref" 2>/dev/null || echo image/png)
  [[ $mime == image/* ]] || die "not an image ($mime): ${INPUTS[$idx]}"
  base64 -w0 "$ref" > "$TMP/ref$idx"
  jq --rawfile d "$TMP/ref$idx" --arg m "$mime" '. + [{type: "image", data: $d, mime_type: $m}]' \
    "$TMP/input.json" > "$TMP/input2.json" && mv "$TMP/input2.json" "$TMP/input.json"
done

build_body() {  # build_body MODEL -> writes $TMP/body.json
  if [[ $PROVIDER == openrouter ]]; then
    # OpenRouter always returns PNG; a jpeg request is converted locally after download.
    jq -n --arg model "$1" --slurpfile input "$TMP/input.json" \
      --arg aspect "$ASPECT" --arg size "$SIZE" --arg zdr "$ZDR" --argjson extra "$EXTRA" \
      '{model: $model,
        messages: [{role: "user", content: [$input[0][] | if .type == "image"
          then {type: "image_url", image_url: {url: ("data:" + .mime_type + ";base64," + .data)}}
          else . end]}],
        modalities: ["image", "text"],
        provider: ({data_collection: "deny"}
          + (if ($zdr | ascii_downcase) | test("^(1|true|yes|on)$") then {zdr: true} else {} end))}
       + (if $aspect != "" or $size != "" then {image_config: ({}
           + (if $aspect != "" then {aspect_ratio: $aspect} else {} end)
           + (if $size   != "" then {image_size: $size}     else {} end))} else {} end)
       + $extra' > "$TMP/body.json"
  else
    jq -n --arg model "$1" --slurpfile input "$TMP/input.json" \
      --arg aspect "$ASPECT" --arg size "$SIZE" --arg fmt "$FORMAT" --argjson extra "$EXTRA" \
      '{model: $model, input: $input[0], store: false,
        response_format: ({type: "image"}
          + (if $aspect != "" then {aspect_ratio: $aspect} else {} end)
          + (if $size   != "" then {image_size: $size}     else {} end)
          + (if $fmt    != "" then {mime_type: ("image/" + $fmt)} else {} end))}
       + $extra' > "$TMP/body.json"
  fi
}
build_body "$MODEL"

if ((DRY_RUN)); then
  jq '(.input[]? | select(.type == "image") | .data) |= (.[:60] + "...(truncated)")
      | (.messages[]?.content[]? | select(.type == "image_url") | .image_url.url) |= (.[:60] + "...(truncated)")' \
    "$TMP/body.json"
  exit 0
fi

# Read the key from the env file without sourcing it (sourcing would run code).
[[ -n $ENV_FILE ]] || die "no env file configured: set IMAGE_GATEWAY_${P_UP}_ENV_FILE in $SKILL_DIR/config.env"
ENV_FILE=$(expand "$ENV_FILE")
[[ -f $ENV_FILE ]] || die "env file not found: $ENV_FILE (add a line $KEY_VAR=... from $KEY_URL)"
KEY=$(sed -n "s/^[[:space:]]*\(export[[:space:]]\{1,\}\)\{0,1\}$KEY_VAR=//p" "$ENV_FILE" | tail -n1 \
      | sed -e 's/[[:space:]]*$//' -e 's/^["'\'']//' -e 's/["'\'']$//')
[[ -n $KEY ]] || die "$KEY_VAR is missing or empty in $ENV_FILE (get one at $KEY_URL)"
key_header() {  # a curl config line, read from stdin so the key never shows in `ps`
  if [[ $PROVIDER == openrouter ]]; then
    printf 'header = "Authorization: Bearer %s"\n' "$KEY"
  else
    printf 'header = "x-goog-api-key: %s"\n' "$KEY"
  fi
}

# Decide where files go: a directory, or an explicit file path.
if [[ $OUT =~ \.(png|jpe?g)$ ]]; then
  OUT_DIR=$(dirname "$OUT"); NAME=$(basename "${OUT%.*}")
else
  OUT_DIR=$OUT
fi
mkdir -p "$OUT_DIR"
if [[ -z $NAME ]]; then
  slug=$(printf '%s' "$PROMPT" | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | cut -c1-40 | sed 's/^-*//; s/-*$//')
  NAME="$(date +%Y%m%d-%H%M%S)-${slug:-image}"
fi

post() {
  key_header | curl -sS -K - \
    -X POST "$API_URL" \
    -H "Content-Type: application/json" \
    --data-binary "@$TMP/body.json" \
    --max-time "${IMAGE_GATEWAY_TIMEOUT:-300}" \
    -o "$TMP/resp.json" -w '%{http_code}'
}
transient() { [[ $1 == 429 || $1 == 500 || $1 == 502 || $1 == 503 || $1 == 504 || $1 == 000 ]]; }

# One request = one image. Retries 429/5xx with backoff, then falls back once
# to the fallback model (only when the model came from config, not -m).
request_image() {
  local try attempts=${IMAGE_GATEWAY_RETRIES:-3} wait_s
  for ((try = 1; ; try++)); do
    http=$(post) || http=000
    transient "$http" || break
    ((try < attempts)) || break
    wait_s=$((try * 10))
    say "HTTP $http (attempt $try/$attempts), retrying in ${wait_s}s ..."
    sleep "$wait_s"
  done
  if transient "$http" && ((!MODEL_FROM_FLAG)) && [[ -n $FALLBACK && $FALLBACK != "$MODEL" ]]; then
    say "HTTP $http from $MODEL; falling back to $FALLBACK for the rest of this run"
    MODEL=$FALLBACK; FALLBACK=""
    build_body "$MODEL"
    http=$(post) || http=000
  fi
  [[ $http != 000 ]] || die "request failed (network or timeout)"
  if [[ $http != 2* ]]; then
    local msg hint=""
    msg=$(jq -r '.error | "\(.status // .code // ""): \(.message // .)"' "$TMP/resp.json" 2>/dev/null || true)
    [[ -n $msg ]] || msg=$(head -c 500 "$TMP/resp.json")
    if [[ $PROVIDER == openrouter ]]; then
      case "$http" in
        401) hint=" The key was rejected (revoked, or its account is gone); create a new one at $KEY_URL and replace it in $ENV_FILE." ;;
        402) hint=" The account is out of credits: https://openrouter.ai/settings/credits" ;;
        404) hint=" With zero data retention on, no provider for $MODEL qualifies; see SKILL.md before turning ZDR off." ;;
      esac
    fi
    die "HTTP $http from $API_NAME: $msg$hint"
  fi
}

# Gemini direct only: prices in USD per 1M tokens, Standard tier
# (aistudio.google.com/docs/pricing, checked 2026-10-19; Lite added 2026-11-29): input, text+thinking output, image output.
# OpenRouter reports the actual charge in usage.cost, so it needs no table.
price_of() {
  case "$1" in
    gemini-3-pro-image*)          echo "2.00 12.00 120.00" ;;
    gemini-nano-banana-2.1*)      echo "1.50 7.50 30.00" ;;
    gemini-3.1-flash-image*)      echo "0.50 3.00 60.00" ;;
    gemini-3.1-flash-lite-image*) echo "0.25 1.50 30.00" ;;
    *)                            echo "" ;;
  esac
}

# convert_to FILE FORMAT -> path of FILE re-encoded as png or jpeg (FILE removed)
convert_to() {
  local src=$1 fmt=$2 ext dst q=()
  ext=$([[ $fmt == jpeg ]] && echo jpg || echo png)
  [[ $fmt == jpeg ]] && q=(-quality 92)
  dst="${src%.*}.$ext"
  if command -v magick >/dev/null; then
    magick "$src" "${q[@]}" "$dst"
  elif command -v ffmpeg >/dev/null; then
    ffmpeg -nostdin -v error -y -i "$src" -q:v 2 "$dst"
  else
    die "the API returned ${src##*.} but $fmt was requested; install ImageMagick or ffmpeg, or ask for png"
  fi
  rm -f "$src"
  printf '%s' "$dst"
}

REQUESTED_MODEL=$MODEL
files=() total_cost=0 cost_known=1 usage_all='[]'
say "generating $COUNT image(s) with $MODEL via $API_NAME ..."
start=$(date +%s)
for ((k = 1; k <= COUNT; k++)); do
  request_image

  if [[ $PROVIDER == openrouter ]]; then
    # The final image is the last entry of message.images, as a data: URL.
    url=$(jq -r '.choices[0].message.images[-1].image_url.url // empty' "$TMP/resp.json")
    if [[ -z $url ]]; then
      txt=$(jq -r '(.choices[0].message.content // "") | tostring' "$TMP/resp.json" | head -c 400)
      die "no image in the response (finish: $(jq -r '.choices[0].finish_reason // "?"' "$TMP/resp.json"))${txt:+. Model said: $txt}"
    fi
    [[ $url == data:image/* ]] || die "unexpected image URL in the response (not a data: URL)"
    mt=${url#data:}; mt=${mt%%;*}
    img=""
  else
    # The final image is the last image block in the model_output steps.
    # (Interim "thought images" are not part of model_output and aren't billed.)
    img=$(jq -c '[.steps[]? | select(.type == "model_output") | .content[]? | select(.type == "image")] | last // empty' "$TMP/resp.json")
    if [[ -z $img ]]; then
      txt=$(jq -r '[.steps[]? | .content[]? | select(.type == "text") | .text] | join(" ")' "$TMP/resp.json" | head -c 400)
      die "no image in the response (status: $(jq -r '.status // "?"' "$TMP/resp.json"))${txt:+. Model said: $txt}"
    fi
    mt=$(jq -r '.mime_type // "image/png"' <<<"$img")
  fi
  case "$mt" in image/jpeg) ext=jpg ;; image/webp) ext=webp ;; *) ext=png ;; esac
  f="$OUT_DIR/$NAME.$ext"
  ((COUNT > 1)) && f="$OUT_DIR/$NAME-$k.$ext"
  if [[ $PROVIDER == openrouter ]]; then
    jq -r '.choices[0].message.images[-1].image_url.url' "$TMP/resp.json" | sed 's/^data:[^,]*,//' | base64 -d > "$f"
  elif jq -e '.data' <<<"$img" >/dev/null; then
    jq -r '.data' <<<"$img" | base64 -d > "$f"
  elif uri=$(jq -er '.uri' <<<"$img"); then
    # Send the key only to the API host; download any other URL without it.
    api_host=$(sed -E 's#^(https://[^/]+).*#\1#' <<<"$API_URL")
    if [[ $uri == "$api_host"/* ]]; then
      # No -L here: curl would forward the key header to a redirect target on
      # another host. Follow any redirect in a second request without the key.
      loc=$(key_header | curl -sSf -K - --max-time 120 -o "$f" -w '%{redirect_url}' "$uri")
      if [[ -n $loc ]]; then
        curl -sSfL --proto '=https' --max-time 120 -o "$f" "$loc"
      fi
    else
      curl -sSfL --proto '=https' --max-time 120 -o "$f" "$uri"
    fi
  else
    die "image block has neither data nor uri"
  fi
  [[ -s $f ]] || die "wrote an empty file: $f"
  # Re-encode when the API's format differs from the one asked for (OpenRouter always sends png).
  want=$([[ $FORMAT == jpeg ]] && echo jpg || echo "${FORMAT:+png}")
  if [[ -n $want && $want != "$ext" ]]; then
    f=$(convert_to "$f" "$FORMAT")
    [[ -s $f ]] || die "conversion to $FORMAT failed"
  fi
  files+=("$(cd "$(dirname "$f")" && pwd)/$(basename "$f")")

  usage=$(jq -c '.usage // {}' "$TMP/resp.json")
  usage_all=$(jq -c --argjson u "$usage" '. + [$u]' <<<"$usage_all")
  if [[ $PROVIDER == openrouter ]]; then
    # The actual charge, in USD.
    c=$(jq -r '.cost // empty' <<<"$usage")
    if [[ -n $c ]]; then
      total_cost=$(jq -n --argjson t "$total_cost" --argjson c "$c" '$t + $c')
    else
      cost_known=0
    fi
    continue
  fi
  # Gemini cost estimate. The API reports tokens, not dollars. Image tokens come from
  # output_tokens_by_modality; other output (caption text) and thinking are
  # billed at the text rate. Pro adds ~100 caption tokens to each image.
  read -r p_in p_txt p_img <<<"$(price_of "$MODEL")" || true
  if [[ -n ${p_img:-} ]]; then
    c=$(jq -n --argjson u "$usage" --argjson a "$p_in" --argjson b "$p_txt" --argjson i "$p_img" \
      '($u.total_output_tokens // 0) as $out
       | ([$u.output_tokens_by_modality[]? | select(.modality == "image") | .tokens] | add // $out) as $img
       | (($u.total_input_tokens // 0) * $a
          + (($u.total_thought_tokens // 0) + ($out - $img)) * $b
          + $img * $i) / 1e6')
    total_cost=$(jq -n --argjson t "$total_cost" --argjson c "$c" '$t + $c')
  else
    cost_known=0
  fi
done
elapsed=$(( $(date +%s) - start ))
((cost_known)) || total_cost=null
is_estimate=$([[ $PROVIDER == openrouter ]] && echo false || echo true)

summary=$(jq -c -n --args \
  --arg model "$MODEL" --arg requested "$REQUESTED_MODEL" --arg prompt "$PROMPT" --arg provider "$PROVIDER" \
  --argjson secs "$elapsed" --argjson cost "$total_cost" --argjson usage "$usage_all" --argjson est "$is_estimate" \
  '{files: $ARGS.positional, provider: $provider, model: $model, fell_back: ($model != $requested),
    cost_usd: (if $cost == null then null else ($cost * 10000 | round / 10000) end),
    cost_is_estimate: $est, usage: $usage, seconds: $secs, prompt: $prompt}' "${files[@]}")

# Keep a running log next to the images: what was made, with what, for how much.
printf '%s\n' "$(jq -c --arg t "$(date -Iseconds)" '{time: $t} + .' <<<"$summary")" >> "$OUT_DIR/.image-gateway-log.jsonl"

printf '%s\n' "$summary"
