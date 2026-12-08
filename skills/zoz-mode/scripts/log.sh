#!/bin/sh
# Append-only 6-column UTC TSV decision logger for unattended runs.
# Usage: log.sh <file> <phase> <decision> <why> <evidence> <result>
set -eu

if [ "$#" -ne 6 ]; then
  echo "usage: log.sh <file> <phase> <decision> <why> <evidence> <result>" >&2
  exit 2
fi

file=$1
phase=$2
decision=$3
why=$4
evidence=$5
result=$6

clean() {
  val=$(printf '%s' "$1" | tr '\r\n\t' '   ' | sed 's/  */ /g; s/^ //; s/ $//')
  case "$val" in
    =* | +* | -* | @*) printf "'%s" "$val" ;;
    *) printf '%s' "$val" ;;
  esac
}

dir=$(dirname "$file")
mkdir -p "$dir"

if [ ! -s "$file" ]; then
  printf 'ts\tphase\tdecision\twhy\tevidence\tresult\n' > "$file"
fi

ts=$(date -u +%Y-%m-%dT%H:%M:%SZ)
printf '%s\t%s\t%s\t%s\t%s\t%s\n' \
  "$ts" \
  "$(clean "$phase")" \
  "$(clean "$decision")" \
  "$(clean "$why")" \
  "$(clean "$evidence")" \
  "$(clean "$result")" >> "$file"
