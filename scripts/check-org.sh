#!/usr/bin/env bash
# Read-only org check shared by every skill's Preflight.
# Needs ORG (target org alias/username) and API_VERSION (pinned in .claude/settings.json).
set -euo pipefail
: "${ORG:?ORG is not set. Add {\"env\":{\"ORG\":\"<alias>\"}} to .claude/settings.local.json or prefix the command with ORG=<alias>}"
: "${API_VERSION:?API_VERSION is not set (pinned in .claude/settings.json)}"
info=$(sf org display -o "$ORG" --json) || { echo "FAIL: cannot reach org '$ORG' (run: sf org login web -a $ORG)"; exit 1; }
user=$(jq -r '.result.username' <<<"$info")
org_api=$(jq -r '.result.apiVersion' <<<"$info")
echo "org: $ORG ($user), org API $org_api, pinned API $API_VERSION"
if [ "$(printf '%s\n%s\n' "$API_VERSION" "$org_api" | sort -V | tail -1)" != "$org_api" ]; then
  echo "FAIL: org API $org_api is older than pinned $API_VERSION"; exit 1
fi
echo "PASS"
