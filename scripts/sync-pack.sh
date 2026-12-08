#!/usr/bin/env bash
# sync-pack.sh - compare this repo's bundled skills with their upstream sources.
#
#   scripts/sync-pack.sh            report drift (default)
#   scripts/sync-pack.sh --apply    copy files that are MISSING (never overwrites an existing file)
#   scripts/sync-pack.sh --check    like the default, but exit 1 when anything drifted (CI)
#
# Sources, in order:
#   $DODDLE_SRC   DoddleOS checkout      default: ~/.doddleos
#   $SOCIAL_SRC   social pack checkout   optional (doddle-social-media-skills)
#
# Nothing is deleted and nothing existing is overwritten: a local edit wins.
# Skills with no available upstream source are reported as UNSOURCED and left alone.

set -u

ROOT=$(cd "$(dirname "$0")/.." && pwd)
DODDLE_SRC=${DODDLE_SRC:-$HOME/.doddleos}
SOCIAL_SRC=${SOCIAL_SRC:-}

MODE=report
case "${1:-}" in
  --apply) MODE=apply ;;
  --check) MODE=check ;;
  "") ;;
  *) echo "usage: $0 [--apply|--check]" >&2; exit 2 ;;
esac

up_to_date=0; missing=0; differing=0; unsourced=0

find_source() {
  local name=$1 d
  case "$name" in
    social-*)  # social-* skills come from the social pack, not from the marketing pack's namesakes
      if [ -n "$SOCIAL_SRC" ] && [ -d "$SOCIAL_SRC/.claude/skills/$name" ]; then
        printf '%s\n' "$SOCIAL_SRC/.claude/skills/$name"; return 0
      fi
      return 1 ;;
  esac
  for d in "$DODDLE_SRC"/*/.claude/skills; do
    if [ -d "$d/$name" ]; then printf '%s\n' "$d/$name"; return 0; fi
  done
  if [ -n "$SOCIAL_SRC" ] && [ -d "$SOCIAL_SRC/.claude/skills/$name" ]; then
    printf '%s\n' "$SOCIAL_SRC/.claude/skills/$name"; return 0
  fi
  return 1
}

compare_dir() {
  local name=$1 src=$2 dst=$3
  if diff -rq "$src" "$dst" >/dev/null 2>&1; then
    up_to_date=$((up_to_date + 1)); return
  fi
  local only missing_n=0 diff_n=0 cosmetic_n=0 line a b
  only=$(diff -rq "$src" "$dst" 2>/dev/null)
  if [ "$MODE" = apply ] && printf '%s\n' "$only" | grep -q '^Only in '; then
    rsync -a --ignore-existing "$src/" "$dst/"
    only=$(diff -rq "$src" "$dst" 2>/dev/null)
    missing=$((missing + 1))
    echo "COPIED    $name: missing file(s) copied"
  fi
  while IFS= read -r line; do
    case "$line" in
      "Only in "*)
        missing_n=$((missing_n + 1)) ;;
      Files*" and "*" differ"*)
        a=${line#Files }; a=${a%% and *}
        b=${line##* and }; b=${b%% differ*}
        if cmp -s <(printf '%s\n' "$(cat "$a")") <(printf '%s\n' "$(cat "$b")"); then
          cosmetic_n=$((cosmetic_n + 1))
        else
          diff_n=$((diff_n + 1))
        fi ;;
    esac
  done <<< "$only"
  if [ "$missing_n" -gt 0 ]; then
    missing=$((missing + missing_n))
    echo "MISSING   $name: $missing_n file(s) not in this repo"
  fi
  if [ "$diff_n" -gt 0 ]; then
    differing=$((differing + diff_n))
    echo "DIFFERS   $name: $diff_n file(s) differ from upstream (kept as-is)"
  fi
  if [ "$cosmetic_n" -gt 0 ]; then
    echo "COSMETIC  $name: $cosmetic_n file(s) differ only by a trailing newline"
  fi
}

echo "sources: $DODDLE_SRC${SOCIAL_SRC:+ + $SOCIAL_SRC}"
echo

for d in "$ROOT"/.claude/skills/*/; do
  name=$(basename "$d")
  case "$name" in common|*-common) continue ;; esac
  if src=$(find_source "$name"); then
    compare_dir "$name" "$src" "$d"
  else
    unsourced=$((unsourced + 1))
  fi
done

for f in "$ROOT"/.claude/agents/*.md; do
  [ -f "$f" ] || continue
  name=$(basename "$f")
  src=""
  for d in "$DODDLE_SRC"/*/.claude/agents; do
    if [ -f "$d/$name" ]; then src="$d/$name"; break; fi
  done
  if [ -n "$src" ]; then
    if cmp -s "$src" "$f"; then up_to_date=$((up_to_date + 1)); else differing=$((differing + 1)); echo "DIFFERS   agent $name"; fi
  else
    unsourced=$((unsourced + 1))
  fi
done

for pair in "doddle_seo:$DODDLE_SRC/doddle-seo-geo-skills/scripts/doddle_seo" "dseo:$DODDLE_SRC/doddle-seo-geo-skills/scripts/dseo"; do
  name=${pair%%:*}; src=${pair#*:}
  [ -d "$ROOT/scripts/$name" ] || [ -f "$ROOT/scripts/$name" ] || continue
  if [ -e "$src" ]; then compare_dir "scripts/$name" "$src" "$ROOT/scripts/$name"; fi
done
if [ -n "$SOCIAL_SRC" ]; then
  for pair in "doddle_social:$SOCIAL_SRC/scripts/doddle_social" "dsocial:$SOCIAL_SRC/scripts/dsocial"; do
    name=${pair%%:*}; src=${pair#*:}
    [ -e "$ROOT/scripts/$name" ] && [ -e "$src" ] && compare_dir "scripts/$name" "$src" "$ROOT/scripts/$name"
  done
fi

echo
echo "$up_to_date up to date, $missing missing file(s), $differing differing file(s), $unsourced unsourced entr(ies)"
if [ "$unsourced" -gt 0 ] && [ -z "$SOCIAL_SRC" ]; then
  echo "hint: set SOCIAL_SRC to a doddle-social-media-skills checkout to check the social skills"
fi
if [ "$MODE" = apply ]; then
  echo "re-run without --apply to see what is still different"
elif [ "$MODE" = check ] && { [ "$missing" -gt 0 ] || [ "$differing" -gt 0 ]; }; then
  exit 1
fi
