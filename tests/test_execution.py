import subprocess
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import Mock, call, patch

import pytest

from destin.errors import ExecutionError
from destin.execute import execute_plan


@pytest.fixture
def config_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "local" / "destin.toml"
    path.parent.mkdir()
    path.write_text(
        """
[task.release]
run = "echo release"
depends = ["test", "lint"]

[task.test]
run = ["echo unit", "echo integration"]
depends = ["build"]

[task.lint]
run = "echo lint"
depends = ["build"]

[task.build]
run = "echo build"

[task.docs]
run = "echo docs"
""",
        encoding="utf-8",
    )
    return path


@pytest.fixture
def run_command() -> Iterator[Mock]:
    with patch("destin.execute.subprocess.run", autospec=True) as mocked:
        yield mocked


def test_runs_commands_in_order_and_prints_each_command(
    config_file: Path, run_command: Mock, capsys: pytest.CaptureFixture[str]
) -> None:
    execute_plan("test", dry_run=False)

    assert run_command.call_args_list == [
        call("echo build", shell=True, check=True),
        call("echo unit", shell=True, check=True),
        call("echo integration", shell=True, check=True),
    ]
    assert capsys.readouterr().out.splitlines() == [
        "[build] $ echo build",
        "",
        "[test] $ echo unit",
        "",
        "[test] $ echo integration",
        "",
    ]


def test_no_task_name_runs_first_declared_task_and_its_dependencies(
    config_file: Path, run_command: Mock
) -> None:
    execute_plan(None, dry_run=False)

    commands = [invocation.args[0] for invocation in run_command.call_args_list]

    # Both branches need build. It should run once, before either branch.
    assert commands[0] == "echo build"
    assert commands[-1] == "echo release"
    assert sorted(commands) == sorted(
        ["echo build", "echo unit", "echo integration", "echo lint", "echo release"]
    )
    assert commands.index("echo unit") < commands.index("echo integration")


def test_dry_run_prints_plan_without_running_commands(
    config_file: Path, run_command: Mock, capsys: pytest.CaptureFixture[str]
) -> None:
    execute_plan("test", dry_run=True)

    run_command.assert_not_called()
    assert capsys.readouterr().out.splitlines() == [
        "[build] $ echo build",
        "[test] $ echo unit",
        "[test] $ echo integration",
    ]


def test_unknown_task_raises_execution_error(
    config_file: Path, run_command: Mock
) -> None:
    with pytest.raises(ExecutionError, match=r"^Task 'missing' not defined\.$"):
        execute_plan("missing", dry_run=False)

    run_command.assert_not_called()


def test_failed_command_stops_remaining_commands_and_dependent_tasks(
    config_file: Path, run_command: Mock
) -> None:
    def fail_unit_tests(command: str, *, shell: bool, check: bool) -> None:
        if command == "echo unit":
            raise subprocess.CalledProcessError(1, command)

    run_command.side_effect = fail_unit_tests

    with pytest.raises(subprocess.CalledProcessError) as exc_info:
        execute_plan("release", dry_run=False)

    assert exc_info.value.cmd == "echo unit"
    commands = [invocation.args[0] for invocation in run_command.call_args_list]
    assert commands[-1] == "echo unit"
    assert "echo integration" not in commands
    assert "echo release" not in commands
