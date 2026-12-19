# openclaw-designer

![](https://img.shields.io/gitlab/pipeline-status/otium-hq/openclaw-designer?branch=main&logo=gitlab)

Run a dedicated OpenClaw graphic designer inside [Open Design](https://open-design.ai) over ACP. One command installs the launcher, the Open Design agent profile, and the role prompt.

## What it installs

1. `~/.local/bin/openclaw-designer-acp` — ACP launcher Open Design spawns as the agent binary.
2. `~/.open-design/agents.local.json` — an `openclaw-designer` entry next to your other local agents.
3. `~/.openclaw/workspace-designer/AGENTS.md` — the graphic-designer role prompt (OpenClaw loads it into that agent's system prompt).

## Quick start

Requirements: OpenClaw CLI with a reachable Gateway, Open Design v0.25 or newer, `bash`, `python3`.

$$$bash
./install.sh
$$$

To also create the dedicated OpenClaw agent and bind the profile to it:

$$$bash
OPENCLAW_DESIGNER_SETUP_AGENT=1 OPENCLAW_DESIGNER_SESSION=agent:designer:od ./install.sh
$$$

The dedicated agent matters: the role prompt lives in the workspace `AGENTS.md`, and OpenClaw only loads it for sessions under that agent. Without it, Open Design's default isolated `acp-bridge:<uuid>` sessions run under your default agent.

Then restart Open Design (or reload its daemon) and pick **OpenClaw Designer** in the agent picker.

## How the launcher behaves

- `openclaw-designer-acp --version` runs `openclaw --version`, which is how Open Design probes agent versions.
- Every other invocation execs `openclaw acp` with the options below and forwards any remaining arguments (for example `--verbose`).
- stdout is the ACP JSON-RPC stream. Diagnostics go to stderr only.
- No host, session key, home path, or token is hardcoded.

### Gateway URL

Uses `OPENCLAW_DESIGNER_URL` (`--url`) when set. Otherwise OpenClaw resolves `gateway.remote.url` from its own config, or localhost.

### Session

| Setting | Result |
| --- | --- |
| `OPENCLAW_DESIGNER_SESSION` | `--session <key>`, e.g. `agent:designer:od` |
| `OPENCLAW_DESIGNER_SESSION_LABEL` | `--session-label <label>` when no session key is set |
| neither | OpenClaw's default isolated `acp-bridge:<uuid>` sessions |

### Gateway token

Exported to the child process as `OPENCLAW_GATEWAY_TOKEN` so it never appears in argv or process listings. First present source wins:

1. `OPENCLAW_GATEWAY_TOKEN` already in the environment
2. `OPENCLAW_DESIGNER_TOKEN_FILE` (plain token file)
3. `$OPENCLAW_STATE_DIR/node.systemd.env` (default `~/.openclaw/node.systemd.env`, written by `openclaw node install --auth-from-env`)
4. `~/.openclaw/.env`

If none exists, the launcher still starts OpenClaw; OpenClaw may authenticate from its config or fail with its own error.

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `OPENCLAW_BIN` | `openclaw` on PATH | Override the OpenClaw binary |
| `OPENCLAW_DESIGNER_URL` | OpenClaw config | Gateway WebSocket URL |
| `OPENCLAW_DESIGNER_SESSION` | none | Gateway session key to attach |
| `OPENCLAW_DESIGNER_SESSION_LABEL` | none | Existing session label to attach |
| `OPENCLAW_DESIGNER_TOKEN_FILE` | none | File holding the gateway token |

Installer-only variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `BIN_DIR` | `~/.local/bin` | Where the launcher is installed |
| `OD_AGENTS_CONFIG` | `~/.open-design/agents.local.json` | Open Design local agent config to merge into |
| `OPENCLAW_DESIGNER_WORKSPACE` | `~/.openclaw/workspace-designer` | Workspace that receives `AGENTS.md` |
| `OPENCLAW_DESIGNER_NAME` | `OpenClaw Designer` | Display name in Open Design |
| `OPENCLAW_DESIGNER_SETUP_AGENT=1` | off | Run `openclaw agents add designer` and default the session to `agent:designer:od` |
| `OPENCLAW_DESIGNER_FORCE_ROLE=1` | off | Replace an existing workspace `AGENTS.md` |

`OPENCLAW_BIN`, `OPENCLAW_DESIGNER_URL`, `_SESSION`, and `_SESSION_LABEL` present at install time are embedded into the profile's `env`. Tokens are never embedded.

## The role prompt

`role/AGENTS.md` defines the designer's identity, how it uses OpenClaw tools, how it asks the user questions, and its safety limits. Design standards and instruction priority stay with the Open Design charter, skill, and design system; the role prompt does not duplicate or override them.

Edit the copy in the designer workspace to customize it (or edit `role/AGENTS.md` in this repo and reinstall with `OPENCLAW_DESIGNER_FORCE_ROLE=1`).

## Verify the install

$$$bash
$HOME/.local/bin/openclaw-designer-acp --version
curl -fsS http://127.0.0.1:7456/api/agents | python3 -m json.tool | less
$$$

In the `/api/agents` output the `openclaw-designer` entry should report `available: true`.

## Uninstall

$$$bash
rm ~/.local/bin/openclaw-designer-acp
# remove the entry with "id": "openclaw-designer" from ~/.open-design/agents.local.json
rm -r ~/.openclaw/workspace-designer
$$$

## Development

$$$bash
uv run poe checks   # black, ruff, shellcheck
uv run poe cover    # pytest + coverage
$$$

Tests drive the real launcher and installer with a stub `openclaw` binary and a throwaway `HOME`.
