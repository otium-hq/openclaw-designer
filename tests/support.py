"""Shared helpers for wrapper and installer tests: paths, a stub openclaw, running the wrapper."""

import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parent.parent
WRAPPER = REPO / "bin/openclaw-designer-acp"
INSTALLER = REPO / "install.sh"
ROLE = REPO / "role/AGENTS.md"
# Reason: a PATH with the basic tools but no openclaw; NixOS keeps them outside /usr/bin
SYSTEM_PATH = ":".join(
    dict.fromkeys(
        str(Path(found).parent)
        for tool in ("bash", "sed", "tr", "tail", "env", "python3")
        if (found := shutil.which(tool, path="/usr/bin:/bin") or shutil.which(tool))
    )
)

# Reason: stub records argv and environment so tests assert what openclaw acp actually receives
STUB = """#!/usr/bin/env bash
if [ -n "${STUB_ARGS_LOG:-}" ]; then
  printf '%s\\n' "$@" > "$STUB_ARGS_LOG"
fi
if [ -n "${STUB_ENV_LOG:-}" ]; then
  env > "$STUB_ENV_LOG"
fi
printf 'stub-openclaw\\n'
"""


def make_stub(directory: Path, name: str = "openclaw", body: str = STUB) -> Path:
    """Write an executable fake openclaw binary into directory."""
    path = directory / name
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)
    return path


def run_wrapper(
    harness: SimpleNamespace,
    *args: str,
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run the repository wrapper with the harness environment plus overrides."""
    env = {**harness.env, **(extra_env or {})}
    return subprocess.run(
        [str(WRAPPER), *args],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
