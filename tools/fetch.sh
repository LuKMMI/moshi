#!/usr/bin/env bash
# Usage: fetch.sh <dest_file> <higgsfield_result_url>
set -euo pipefail
mkdir -p "$(dirname "$1")"
curl -sS --retry 3 -o "$1" "$2"
echo "$1 $(du -h "$1" | cut -f1)"
