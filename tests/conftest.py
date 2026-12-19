"""Shared fixtures for wrapper and installer tests."""

import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parent.parent
WRAPPER = REPO / "bin/openclaw-designer-acp"
INSTALLER = REPO / "install.sh"
ROLE = REPO / "role/AGENTS.md"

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


@pytest.fixture
def harness(tmp_path: Path) -> SimpleNamespace:
    """Isolated HOME, stub openclaw on PATH, and log paths."""
    home = tmp_path / "home"
    home.mkdir()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    make_stub(bin_dir)
    args_log = tmp_path / "args.log"
    env_log = tmp_path / "env.log"
    env = {
        "HOME": str(home),
        "PATH": f"{bin_dir}:/usr/bin:/bin",
        "STUB_ARGS_LOG": str(args_log),
        "STUB_ENV_LOG": str(env_log),
    }
    return SimpleNamespace(
        home=home,
        bin_dir=bin_dir,
        args_log=args_log,
        env_log=env_log,
        env=env,
    )
