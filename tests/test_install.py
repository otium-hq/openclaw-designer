"""Behavior of install.sh."""

import json
import os
import stat
import subprocess
from pathlib import Path

from support import INSTALLER, ROLE, SYSTEM_PATH, WRAPPER, make_stub


def clean_env(home: Path, **overrides: str) -> dict[str, str]:
    """Environment with isolated HOME and no inherited designer settings."""
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("OPENCLAW_DESIGNER_")
        and key not in {"BIN_DIR", "OD_AGENTS_CONFIG"}
    }
    env["HOME"] = str(home)
    env.update(overrides)
    return env


def run_install(home: Path, **overrides: str) -> subprocess.CompletedProcess[str]:
    """Run the repo installer against a throwaway HOME."""
    return subprocess.run(
        ["bash", str(INSTALLER)],
        capture_output=True,
        text=True,
        env=clean_env(home, **overrides),
        check=False,
    )


def profile(home: Path) -> dict[str, object]:
    """The Open Design agent config written by the installer."""
    return json.loads(
        (home / ".open-design/agents.local.json").read_text(encoding="utf-8")
    )


def designer_entry(home: Path) -> dict[str, object]:
    """The openclaw-designer agent entry."""
    agents = profile(home)["agents"]
    assert isinstance(agents, list)
    entry = next(agent for agent in agents if agent["id"] == "openclaw-designer")
    assert isinstance(entry, dict)
    return entry


def test_fresh_install_installs_all_three_parts(tmp_path: Path) -> None:
    home = tmp_path / "home"
    home.mkdir()
    proc = run_install(home)
    assert proc.returncode == 0, proc.stderr
    launcher = home / ".local/bin/openclaw-designer-acp"
    assert launcher.read_text(encoding="utf-8") == WRAPPER.read_text(encoding="utf-8")
    assert launcher.stat().st_mode & stat.S_IXUSR
    entry = designer_entry(home)
    assert entry == {
        "id": "openclaw-designer",
        "name": "OpenClaw Designer",
        "baseAgent": "vibe",
        "bin": "openclaw-designer-acp",
        "versionArgs": ["--version"],
    }
    assert (home / ".openclaw/workspace-designer/AGENTS.md").read_text(
        encoding="utf-8"
    ) == ROLE.read_text(encoding="utf-8")


def test_second_install_is_idempotent(tmp_path: Path) -> None:
    home = tmp_path / "home"
    home.mkdir()
    assert run_install(home).returncode == 0
    first = (home / ".open-design/agents.local.json").read_text(encoding="utf-8")
    proc = run_install(home)
    assert proc.returncode == 0, proc.stderr
    assert (home / ".open-design/agents.local.json").read_text(
        encoding="utf-8"
    ) == first
    assert len(profile(home)["agents"]) == 1
    assert "role prompt up to date" in proc.stdout


def test_other_agents_and_keys_are_preserved(tmp_path: Path) -> None:
    home = tmp_path / "home"
    home.mkdir()
    config_path = home / ".open-design/agents.local.json"
    config_path.parent.mkdir(parents=True)
    existing = {
        "agents": [{"id": "claude", "name": "Claude Code", "bin": "claude"}],
        "theme": "dark",
    }
    config_path.write_text(json.dumps(existing), encoding="utf-8")
    proc = run_install(home)
    assert proc.returncode == 0, proc.stderr
    data = json.loads(config_path.read_text(encoding="utf-8"))
    assert data["theme"] == "dark"
    assert data["agents"][0] == existing["agents"][0]
    assert [agent["id"] for agent in data["agents"]] == ["claude", "openclaw-designer"]


def test_existing_role_prompt_is_kept_unless_forced(tmp_path: Path) -> None:
    home = tmp_path / "home"
    home.mkdir()
    role_target = home / ".openclaw/workspace-designer/AGENTS.md"
    role_target.parent.mkdir(parents=True)
    role_target.write_text("my own role\n", encoding="utf-8")
    proc = run_install(home)
    assert proc.returncode == 0, proc.stderr
    assert role_target.read_text(encoding="utf-8") == "my own role\n"
    assert "kept existing role prompt" in proc.stdout
    proc = run_install(home, OPENCLAW_DESIGNER_FORCE_ROLE="1")
    assert proc.returncode == 0, proc.stderr
    assert role_target.read_text(encoding="utf-8") == ROLE.read_text(encoding="utf-8")


def test_invalid_existing_config_is_not_clobbered(tmp_path: Path) -> None:
    home = tmp_path / "home"
    home.mkdir()
    config_path = home / ".open-design/agents.local.json"
    config_path.parent.mkdir(parents=True)
    config_path.write_text("{not json", encoding="utf-8")
    proc = run_install(home)
    assert proc.returncode != 0
    assert "not valid JSON" in proc.stderr
    assert config_path.read_text(encoding="utf-8") == "{not json"


def test_custom_locations_and_name(tmp_path: Path) -> None:
    home = tmp_path / "home"
    home.mkdir()
    bin_dir = tmp_path / "custom-bin"
    config_path = tmp_path / "custom/agents.json"
    workspace = tmp_path / "custom-workspace"
    proc = run_install(
        home,
        BIN_DIR=str(bin_dir),
        OD_AGENTS_CONFIG=str(config_path),
        OPENCLAW_DESIGNER_WORKSPACE=str(workspace),
        OPENCLAW_DESIGNER_NAME="Vulcan Designer",
        OPENCLAW_DESIGNER_SESSION="agent:designer:od",
        OPENCLAW_DESIGNER_URL="wss://gateway.example",
    )
    assert proc.returncode == 0, proc.stderr
    assert (bin_dir / "openclaw-designer-acp").exists()
    assert (workspace / "AGENTS.md").exists()
    data = json.loads(config_path.read_text(encoding="utf-8"))
    entry = data["agents"][0]
    assert entry["name"] == "Vulcan Designer"
    assert entry["env"] == {
        "OPENCLAW_DESIGNER_URL": "wss://gateway.example",
        "OPENCLAW_DESIGNER_SESSION": "agent:designer:od",
    }


def test_openclaw_bin_is_embedded_for_spawners_without_it_on_path(
    tmp_path: Path,
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    proc = run_install(home, OPENCLAW_BIN="/opt/openclaw/bin/openclaw")
    assert proc.returncode == 0, proc.stderr
    assert designer_entry(home)["env"] == {"OPENCLAW_BIN": "/opt/openclaw/bin/openclaw"}


def test_setup_agent_creates_designer_agent_and_session(tmp_path: Path) -> None:
    home = tmp_path / "home"
    home.mkdir()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "openclaw.log"
    stub = make_stub(
        bin_dir,
        body=('#!/usr/bin/env bash\nprintf \'%s\\n\' "$@" > "$STUB_LOG"\n'),
    )
    assert stub.exists()
    proc = run_install(
        home,
        PATH=f"{bin_dir}:{os.environ['PATH']}",
        STUB_LOG=str(log),
        OPENCLAW_DESIGNER_SETUP_AGENT="1",
    )
    assert proc.returncode == 0, proc.stderr
    called = log.read_text(encoding="utf-8").splitlines()
    assert called[:3] == ["agents", "add", "designer"]
    assert "--workspace" in called
    assert "--non-interactive" in called
    assert designer_entry(home)["env"] == {
        "OPENCLAW_DESIGNER_SESSION": "agent:designer:od"
    }
    assert (home / ".openclaw/workspace-designer/AGENTS.md").exists()


def test_setup_agent_requires_openclaw(tmp_path: Path) -> None:
    home = tmp_path / "home"
    home.mkdir()
    proc = run_install(
        home,
        PATH=SYSTEM_PATH,
        OPENCLAW_DESIGNER_SETUP_AGENT="1",
    )
    assert proc.returncode != 0
    assert "openclaw not found on PATH" in proc.stderr
