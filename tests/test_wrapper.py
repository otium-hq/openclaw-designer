"""Behavior of the openclaw-designer-acp launcher."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from support import SYSTEM_PATH, make_stub, run_wrapper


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
        "PATH": f"{bin_dir}:{SYSTEM_PATH}",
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


def argv(log: Path) -> list[str]:
    """Logged argv of the stub, or an empty list when never started."""
    if not log.exists():
        return []
    return log.read_text(encoding="utf-8").splitlines()


def child_env(log: Path) -> dict[str, str]:
    """Environment the stub openclaw saw."""
    env: dict[str, str] = {}
    for line in log.read_text(encoding="utf-8").splitlines():
        key, _, value = line.partition("=")
        env[key] = value
    return env


def test_zero_arg_spawn_runs_acp(harness: SimpleNamespace) -> None:
    proc = run_wrapper(harness)
    assert proc.returncode == 0
    assert argv(harness.args_log) == ["acp"]
    assert proc.stdout == "stub-openclaw\n"


def test_version_probe_is_passed_through(harness: SimpleNamespace) -> None:
    proc = run_wrapper(harness, "--version")
    assert proc.returncode == 0
    assert argv(harness.args_log) == ["--version"]


def test_openclaw_bin_override_wins_over_path(
    harness: SimpleNamespace, tmp_path: Path
) -> None:
    alt = make_stub(tmp_path, "openclaw-alt")
    alt_log = tmp_path / "alt.log"
    env = {"OPENCLAW_BIN": str(alt)}
    proc = run_wrapper(
        harness, "--version", extra_env={**env, "STUB_ARGS_LOG": str(alt_log)}
    )
    assert proc.returncode == 0
    assert argv(alt_log) == ["--version"]
    assert argv(harness.args_log) == []


def test_missing_openclaw_fails_on_stderr(harness: SimpleNamespace) -> None:
    proc = run_wrapper(harness, extra_env={"PATH": SYSTEM_PATH})
    assert proc.returncode == 1
    assert proc.stdout == ""
    assert "openclaw not found on PATH" in proc.stderr


def test_non_executable_openclaw_bin_fails(
    harness: SimpleNamespace, tmp_path: Path
) -> None:
    fake = tmp_path / "not-executable"
    fake.write_text("", encoding="utf-8")
    proc = run_wrapper(harness, extra_env={"OPENCLAW_BIN": str(fake)})
    assert proc.returncode == 1
    assert "not executable" in proc.stderr


def test_url_and_session_reach_acp(harness: SimpleNamespace) -> None:
    proc = run_wrapper(
        harness,
        extra_env={
            "OPENCLAW_DESIGNER_URL": "wss://gateway.example",
            "OPENCLAW_DESIGNER_SESSION": "agent:designer:od",
        },
    )
    assert proc.returncode == 0
    assert argv(harness.args_log) == [
        "acp",
        "--url",
        "wss://gateway.example",
        "--session",
        "agent:designer:od",
    ]


def test_session_label_used_without_session(harness: SimpleNamespace) -> None:
    proc = run_wrapper(
        harness, extra_env={"OPENCLAW_DESIGNER_SESSION_LABEL": "design inbox"}
    )
    assert proc.returncode == 0
    assert argv(harness.args_log) == ["acp", "--session-label", "design inbox"]


def test_session_key_wins_over_label(harness: SimpleNamespace) -> None:
    proc = run_wrapper(
        harness,
        extra_env={
            "OPENCLAW_DESIGNER_SESSION": "agent:designer:od",
            "OPENCLAW_DESIGNER_SESSION_LABEL": "design inbox",
        },
    )
    assert proc.returncode == 0
    assert "--session" in argv(harness.args_log)
    assert "--session-label" not in argv(harness.args_log)


def test_extra_args_are_forwarded(harness: SimpleNamespace) -> None:
    proc = run_wrapper(harness, "--verbose", "--provenance", "off")
    assert proc.returncode == 0
    assert argv(harness.args_log) == ["acp", "--verbose", "--provenance", "off"]


def test_gateway_token_env_is_passed_through(harness: SimpleNamespace) -> None:
    token = "env-token-value"
    proc = run_wrapper(harness, extra_env={"OPENCLAW_GATEWAY_TOKEN": token})
    assert proc.returncode == 0
    assert child_env(harness.env_log)["OPENCLAW_GATEWAY_TOKEN"] == token
    assert all(token not in arg for arg in argv(harness.args_log))


def test_token_file_is_loaded_into_env(
    harness: SimpleNamespace, tmp_path: Path
) -> None:
    token_file = tmp_path / "token"
    token_file.write_text("file-token\n", encoding="utf-8")
    proc = run_wrapper(
        harness, extra_env={"OPENCLAW_DESIGNER_TOKEN_FILE": str(token_file)}
    )
    assert proc.returncode == 0
    assert child_env(harness.env_log)["OPENCLAW_GATEWAY_TOKEN"] == "file-token"
    assert all("file-token" not in arg for arg in argv(harness.args_log))


def test_missing_token_file_fails(harness: SimpleNamespace, tmp_path: Path) -> None:
    proc = run_wrapper(
        harness, extra_env={"OPENCLAW_DESIGNER_TOKEN_FILE": str(tmp_path / "missing")}
    )
    assert proc.returncode == 1
    assert "cannot read OPENCLAW_DESIGNER_TOKEN_FILE" in proc.stderr
    assert argv(harness.args_log) == []


def test_token_from_node_systemd_env(harness: SimpleNamespace) -> None:
    state = harness.home / ".openclaw"
    state.mkdir()
    (state / "node.systemd.env").write_text(
        'OTHER=1\nOPENCLAW_GATEWAY_TOKEN="node-token"\n', encoding="utf-8"
    )
    proc = run_wrapper(harness)
    assert proc.returncode == 0
    assert child_env(harness.env_log)["OPENCLAW_GATEWAY_TOKEN"] == "node-token"


def test_token_from_openclaw_dotenv(harness: SimpleNamespace) -> None:
    state = harness.home / ".openclaw"
    state.mkdir()
    (state / ".env").write_text(
        "OPENCLAW_GATEWAY_TOKEN=dotenv-token\n", encoding="utf-8"
    )
    proc = run_wrapper(harness)
    assert proc.returncode == 0
    assert child_env(harness.env_log)["OPENCLAW_GATEWAY_TOKEN"] == "dotenv-token"


def test_node_env_file_wins_over_dotenv(harness: SimpleNamespace) -> None:
    state = harness.home / ".openclaw"
    state.mkdir()
    (state / "node.systemd.env").write_text(
        "OPENCLAW_GATEWAY_TOKEN=node-token\n", encoding="utf-8"
    )
    (state / ".env").write_text(
        "OPENCLAW_GATEWAY_TOKEN=dotenv-token\n", encoding="utf-8"
    )
    proc = run_wrapper(harness)
    assert proc.returncode == 0
    assert child_env(harness.env_log)["OPENCLAW_GATEWAY_TOKEN"] == "node-token"


def test_runs_without_any_token(harness: SimpleNamespace) -> None:
    proc = run_wrapper(harness)
    assert proc.returncode == 0
    assert "OPENCLAW_GATEWAY_TOKEN" not in child_env(harness.env_log)


def test_stdout_carries_only_child_output(harness: SimpleNamespace) -> None:
    proc = run_wrapper(
        harness, extra_env={"OPENCLAW_DESIGNER_SESSION": "agent:designer:od"}
    )
    assert proc.stdout == "stub-openclaw\n"
