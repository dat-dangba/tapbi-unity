#!/bin/bash
# Copy Tapbi instruction files from ./template into a Unity project.
# Usage:
#   setup.sh <project_dir>                       # dry run: detect versions, list file status
#   setup.sh <project_dir> --apply               # write NEW files only, keep existing ones
#   setup.sh <project_dir> --apply --overwrite "<rel1>,<rel2>|all"
#                                                # also overwrite these DIFF files (prefix match,
#                                                # e.g. "Assets/ScriptTemplates" = whole folder)
#   add --relink to replace a Custom Instructions link that points to another file
# Status per file: NEW (missing), SAME (identical, skipped), DIFF (exists, different).
# After the files, links Assets/AssistantCustomInstructions.txt as the Unity AI Assistant
# Custom Instructions file: ProjectSettings/Packages/com.unity.ai.assistant/Settings.json,
# field CustomInstructionsGUID (= GUID of the .txt; its .meta is created if missing).
# Also creates the Docs/ folders (GDD, PSD, Specs, Tasks) if missing.
# .meta files are never copied: Unity generates them.
set -u
dir="${1:-}"; shift || true
apply=0; overwrite=""; relink=0
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) apply=1 ;;
    --overwrite) overwrite="${2:-}"; shift ;;
    --relink) relink=1 ;;
  esac
  shift
done

[ -n "$dir" ] || { echo "ERROR: missing <project_dir>"; exit 2; }
dir="$(cd "$dir" 2>/dev/null && pwd)" || { echo "ERROR: folder not found"; exit 2; }
[ -d "$dir/Assets" ] && [ -d "$dir/ProjectSettings" ] || { echo "ERROR: not a Unity project (needs Assets/ and ProjectSettings/): $dir"; exit 2; }

tpl="$(cd "$(dirname "$0")" && pwd)/template"
name="$(basename "$dir")"
unity="$(sed -n 's/^m_EditorVersion: *//p' "$dir/ProjectSettings/ProjectVersion.txt" 2>/dev/null | head -1 | tr -d '\r')"
[ -n "$unity" ] || unity="(unknown)"

# URP: resolved version in packages-lock.json first, then manifest.json
urp=""
if [ -f "$dir/Packages/packages-lock.json" ]; then
  urp="$(perl -0ne 'print $1 if /"com\.unity\.render-pipelines\.universal"\s*:\s*\{[^}]*?"version"\s*:\s*"([^"]+)"/s' "$dir/Packages/packages-lock.json")"
fi
if [ -z "$urp" ] && [ -f "$dir/Packages/manifest.json" ]; then
  urp="$(perl -ne 'print $1 if /"com\.unity\.render-pipelines\.universal"\s*:\s*"([^"]+)"/' "$dir/Packages/manifest.json")"
fi
if [ -n "$urp" ]; then rp="URP $urp"; else rp="Built-in Render Pipeline (no URP package)"; fi

echo "PROJECT=$name"
echo "DIR=$dir"
echo "UNITY=$unity"
echo "PIPELINE=$rp"

tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
(cd "$tpl" && find . -type f ! -name '*.meta' ! -name '.DS_Store' | sed 's|^\./||' | sort) > "$tmp/list"

in_overwrite() { # $1 = rel path
  [ "$overwrite" = "all" ] && return 0
  local IFS=','; local p
  for p in $overwrite; do
    p="${p#"${p%%[![:space:]]*}"}"; p="${p%"${p##*[![:space:]]}"}"; p="${p%/}"
    [ -n "$p" ] || continue
    case "$1" in "$p"|"$p"/*) return 0 ;; esac
  done
  return 1
}

new=0; same=0; diff=0; wrote=0
while IFS= read -r rel; do
  out="$tmp/r/$rel"; mkdir -p "$(dirname "$out")"
  case "$rel" in
    CLAUDE.md|Assets/AssistantCustomInstructions.txt|Assets/AssistantCustomInstructions_VI.txt)
      P="$name" U="$unity" R="$rp" perl -pe 's/\{\{PROJECT_NAME\}\}/$ENV{P}/g; s/\{\{UNITY_VERSION\}\}/$ENV{U}/g; s/\{\{RENDER_PIPELINE\}\}/$ENV{R}/g' "$tpl/$rel" > "$out" ;;
    *) cp "$tpl/$rel" "$out" ;;
  esac
  dst="$dir/$rel"
  if [ ! -e "$dst" ]; then st=NEW; new=$((new+1))
  elif cmp -s "$out" "$dst"; then st=SAME; same=$((same+1))
  else st=DIFF; diff=$((diff+1)); fi
  act=""
  if [ $apply -eq 1 ]; then
    if [ $st = NEW ] || { [ $st = DIFF ] && in_overwrite "$rel"; }; then
      mkdir -p "$(dirname "$dst")" && cp "$out" "$dst" && { act=" -> WRITTEN"; wrote=$((wrote+1)); }
    elif [ $st = DIFF ]; then act=" -> KEPT"; fi
  fi
  echo "$st $rel$act"
done < "$tmp/list"

echo "SUMMARY new=$new same=$same diff=$diff written=$wrote mode=$([ $apply -eq 1 ] && echo apply || echo dry-run)"

# ---- Docs layout used by write-feature-spec / implement-task / create-ui ----
# Folders only, never touches existing content. An empty new folder gets a .gitkeep so git keeps it.
for d in Docs/GDD Docs/PSD Docs/Specs Docs/Tasks; do
  if [ -d "$dir/$d" ]; then echo "DIR SAME $d"; continue; fi
  act=""
  if [ $apply -eq 1 ]; then mkdir -p "$dir/$d" && touch "$dir/$d/.gitkeep" && act=" -> CREATED"; fi
  echo "DIR NEW $d$act"
done
if [ $apply -eq 1 ] && [ -f "$dir/Assets/AssistantCustomInstructions.txt" ]; then
  echo "EN_CHARS=$(wc -m < "$dir/Assets/AssistantCustomInstructions.txt" | tr -d ' ') (limit 16384)"
fi

# ---- Unity AI Assistant: Project Settings > AI > Assistant > Custom Instructions ----
# The package stores the file by GUID in ProjectSettings/Packages/com.unity.ai.assistant/Settings.json
# (AssistantProjectPreferences, JsonUtility). An open Editor caches that file in memory until the
# next domain reload, so UNITY_OPEN=1 + ASSISTANT_LINK=SET means: reload scripts (see SKILL.md).
ci="Assets/AssistantCustomInstructions.txt"
sj="$dir/ProjectSettings/Packages/com.unity.ai.assistant/Settings.json"
open=0
ps -axo args= 2>/dev/null | grep -iE -- "-(projectpath|createproject) $dir( |\$)" | grep -qiv -- "-batchmode" && open=1
echo "UNITY_OPEN=$open"
grep -q '"com.unity.ai.assistant"' "$dir/Packages/manifest.json" 2>/dev/null && pkg=installed || pkg=missing

link() {
  if [ ! -f "$dir/$ci" ] && [ $apply -eq 0 ] && [ -f "$tpl/$ci" ]; then echo "ASSISTANT_LINK=WILL_SET (new file) pkg=$pkg"; return; fi
  if [ ! -f "$dir/$ci" ]; then echo "ASSISTANT_LINK=SKIP (no $ci) pkg=$pkg"; return; fi
  local guid cur other note=""
  guid="$(sed -n 's/^guid: *//p' "$dir/$ci.meta" 2>/dev/null | head -1 | tr -d '\r ')"
  cur="$(perl -ne 'print $1 if /"CustomInstructionsGUID"\s*:\s*"([^"]*)"/' "$sj" 2>/dev/null)"
  if [ -n "$guid" ] && [ "$cur" = "$guid" ]; then echo "ASSISTANT_LINK=ALREADY pkg=$pkg"; return; fi
  if [ -n "$cur" ]; then # linked to some other asset that still exists? then only with --relink
    other="$(cd "$dir" && grep -rl --include='*.meta' "^guid: $cur" Assets 2>/dev/null | head -1)"
    other="${other%.meta}"
    if [ -n "$other" ] && [ $relink -eq 0 ]; then echo "ASSISTANT_LINK=OTHER current=$other pkg=$pkg"; return; fi
  fi
  if [ $apply -eq 0 ]; then echo "ASSISTANT_LINK=WILL_SET pkg=$pkg"; return; fi
  if [ -z "$guid" ]; then # no .meta yet: create it so Unity imports the file with this GUID
    guid="$(uuidgen | tr -d '-' | tr 'A-F' 'a-f')"
    printf 'fileFormatVersion: 2\nguid: %s\nTextScriptImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n' "$guid" > "$dir/$ci.meta"
    note=" meta=CREATED"
  fi
  mkdir -p "$(dirname "$sj")"
  if [ -f "$sj" ] && grep -q '"CustomInstructionsGUID"' "$sj"; then
    G="$guid" perl -pi -e 's/("CustomInstructionsGUID"\s*:\s*")[^"]*"/$1$ENV{G}"/' "$sj"
  elif [ -f "$sj" ] && grep -q '"' "$sj"; then
    G="$guid" perl -0pi -e 's/\{/{\n    "CustomInstructionsGUID": "$ENV{G}",/' "$sj"
  else
    printf '{\n    "CustomInstructionsGUID": "%s"\n}' "$guid" > "$sj"
  fi
  echo "ASSISTANT_LINK=SET was=${other:-${cur:-none}}$note pkg=$pkg"
}
link
