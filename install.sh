#!/usr/bin/env bash
# Install the OpenClaw Designer ACP launcher, Open Design agent profile, and role prompt.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${BIN_DIR:-$HOME/.local/bin}"
OD_AGENTS_CONFIG="${OD_AGENTS_CONFIG:-$HOME/.open-design/agents.local.json}"
WORKSPACE="${OPENCLAW_DESIGNER_WORKSPACE:-$HOME/.openclaw/workspace-designer}"
AGENT_NAME="${OPENCLAW_DESIGNER_NAME:-OpenClaw Designer}"
LAUNCHER="openclaw-designer-acp"

if ! command -v python3 >/dev/null 2>&1; then
  echo "install.sh: python3 is required" >&2
  exit 1
fi

# A dedicated OpenClaw agent owns a workspace with the role prompt; default to a session under it.
if [ "${OPENCLAW_DESIGNER_SETUP_AGENT:-0}" = "1" ]; then
  OPENCLAW_FOUND="${OPENCLAW_BIN:-$(command -v openclaw || true)}"
  if [ -z "$OPENCLAW_FOUND" ]; then
    echo "install.sh: openclaw not found on PATH; install it or set OPENCLAW_BIN" >&2
    exit 1
  fi
  if [ -z "${OPENCLAW_DESIGNER_SESSION:-}" ] && [ -z "${OPENCLAW_DESIGNER_SESSION_LABEL:-}" ]; then
    export OPENCLAW_DESIGNER_SESSION="agent:designer:od"
  fi
  "$OPENCLAW_FOUND" agents add designer --workspace "$WORKSPACE" --non-interactive ||
    echo "install.sh: could not add agent 'designer' (it may already exist); continuing" >&2
fi

mkdir -p "$BIN_DIR"
tmp="$(mktemp "$BIN_DIR/.${LAUNCHER}.XXXXXX")"
cp "$REPO/bin/$LAUNCHER" "$tmp"
chmod 0755 "$tmp"
mv -f "$tmp" "$BIN_DIR/$LAUNCHER"
echo "installed launcher: $BIN_DIR/$LAUNCHER"

mkdir -p "$(dirname "$OD_AGENTS_CONFIG")"
python3 - "$OD_AGENTS_CONFIG" "$AGENT_NAME" "$LAUNCHER" <<'PY'
import json
import os
import sys
import tempfile

path, name, launcher = sys.argv[1:4]
entry = {
    "id": "openclaw-designer",
    "name": name,
    "baseAgent": "vibe",
    "bin": launcher,
    "versionArgs": ["--version"],
}
env = {
    key: os.environ[key].strip()
    for key in (
        "OPENCLAW_BIN",
        "OPENCLAW_DESIGNER_URL",
        "OPENCLAW_DESIGNER_SESSION",
        "OPENCLAW_DESIGNER_SESSION_LABEL",
    )
    if os.environ.get(key, "").strip()
}
if env:
    entry["env"] = env

try:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
except FileNotFoundError:
    data = {}
except json.JSONDecodeError as err:
    sys.exit(f"install.sh: {path} is not valid JSON ({err}); fix or remove it and rerun")

if not isinstance(data, dict) or not isinstance(data.get("agents", []), list):
    sys.exit(f"install.sh: {path} has no agents list; fix or remove it and rerun")

agents = data.setdefault("agents", [])
for index, agent in enumerate(agents):
    if isinstance(agent, dict) and agent.get("id") == "openclaw-designer":
        agents[index] = entry
        break
else:
    agents.append(entry)

# Reason: atomic replace so a failed write never truncates the user's agent config
fd, tmp_path = tempfile.mkstemp(dir=os.path.dirname(path) or ".", prefix=".agents.", suffix=".json")
with os.fdopen(fd, "w", encoding="utf-8") as fh:
    json.dump(data, fh, indent=2, ensure_ascii=False)
    fh.write("\n")
os.replace(tmp_path, path)
print(f"installed Open Design profile: {path}")
PY

mkdir -p "$WORKSPACE"
role_target="$WORKSPACE/AGENTS.md"
if [ ! -e "$role_target" ] || [ "${OPENCLAW_DESIGNER_FORCE_ROLE:-0}" = "1" ] || [ "${OPENCLAW_DESIGNER_SETUP_AGENT:-0}" = "1" ]; then
  cp "$REPO/role/AGENTS.md" "$role_target"
  echo "installed role prompt: $role_target"
elif cmp -s "$REPO/role/AGENTS.md" "$role_target"; then
  echo "role prompt up to date: $role_target"
else
  echo "kept existing role prompt: $role_target (set OPENCLAW_DESIGNER_FORCE_ROLE=1 to replace)"
fi

echo
echo "next:"
echo "  1. check the launcher: $BIN_DIR/$LAUNCHER --version"
echo "  2. create the designer agent (once): openclaw agents add designer --workspace \"$WORKSPACE\" --non-interactive"
echo "     or rerun with OPENCLAW_DESIGNER_SETUP_AGENT=1 OPENCLAW_DESIGNER_SESSION=agent:designer:od ./install.sh"
echo "  3. restart Open Design, then pick \"$AGENT_NAME\" in the agent picker"
