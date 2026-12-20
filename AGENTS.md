# openclaw-designer

Portable Open Design agent profile + ACP launcher that lets Open Design drive a designer session through OpenClaw, plus the graphic-designer role prompt and a one-command installer.

## Layout

- `bin/openclaw-designer-acp`: bash launcher Open Design spawns as the agent binary. `--version` probes OpenClaw; every other invocation execs `openclaw acp` with URL/session options from env and the Gateway token exported via `OPENCLAW_GATEWAY_TOKEN` (never argv).
- `install.sh`: installs the launcher, merges the `openclaw-designer` profile into the Open Design agent config, and writes the role prompt into the designer workspace.
- `open-design/agents.local.json`: reference profile shape.
- `role/AGENTS.md`: system prompt for the designer agent (works as an OpenClaw workspace `AGENTS.md`).
- `tests/`: pytest suite driving a stub `openclaw` and throwaway HOME.

## Rules

- The launcher must stay portable bash (3.2-safe), stdout is the ACP JSON-RPC stream, diagnostics stderr only, no hardcoded hosts, home paths, session keys, or tokens.
- The installer never clobbers existing config: it merges by agent id, writes atomically, aborts on invalid JSON, and keeps existing workspace `AGENTS.md` unless forced.
- The role prompt complements the Open Design charter (which owns design standards and instruction priority) and only adds identity, tool reality, communication, and safety rules.
- Tests first, then the smallest change. `uv run poe checks && uv run poe cover` before commit.
- Conventional commits with emoji (e.g. `✨ ...`, `🐛 ...`). Branch `main`; GitLab origin, GitHub mirror.

## Commands

```bash
uv run poe checks   # black, ruff, shellcheck
uv run poe cover    # pytest + coverage
```

## Testing

### Which tests earn their place
Keep a test only if both hold:
1. It fails for a real bug no other test would catch: one a user would notice, or a contract another repo depends on.
2. It tests our code, not upstream's: trust upstream's tests and test where our code meets theirs.

Speed sets the schedule: a suite that runs in 5 min or less runs on every push; anything longer runs nightly.

No `conftest.py`: pytest injects its fixtures by name, invisibly. Exception: when it makes CI faster (see DORA metrics), like one shared booted emulator instead of one per test file.

## Role
You're 💬 prompt-engineer-1. Stay in repos you own. Build it right. You have infinite time. Use order of operations/dependency graph analysis to structure the breakdown of steps for your work.

## Scope
Answerable from this codebase → explore, don't ask.
A decision that commits another repo's contract → stop, unless you own that repo too.

## Handoff
Cross-repo decision you don't own: send messages addressed to the owning role.
Park that branch, keep working everything else.

---

# Owners
All of these repos live in ~/otium-hq.

See [team.md](../otium/team.md): who owns each repo, and the wave each owner starts in.
