import subprocess
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import Mock, call, patch

import pytest

from destin.errors import ExecutionError
from destin.execute import execute_plan

from .helpers import assert_matches_order


@pytest.fixture
def run_command() -> Iterator[Mock]:
    with patch("destin.execute.subprocess.run", autospec=True) as mocked:
        yield mocked


def test_runs_commands_in_order_and_prints_each_command(
    config_file: Path, run_command: Mock, capsys: pytest.CaptureFixture[str]
) -> None:
    execute_plan("test", dry_run=False)

    assert_matches_order(
        run_command.call_args_list,
        [
            call("echo build", shell=True, check=True),
            call("echo unit", shell=True, check=True),
            call("echo integration", shell=True, check=True),
        ],
    )
    assert_matches_order(
        capsys.readouterr().out.splitlines(),
        [
            "[build] $ echo build",
            "",
            "[test] $ echo unit",
            "",
            "[test] $ echo integration",
            "",
        ],
    )


def test_no_task_name_runs_first_declared_task_and_its_dependencies(
    config_file: Path, run_command: Mock
) -> None:
    execute_plan(None, dry_run=False)

    assert_matches_order(
        run_command.call_args_list,
        [
            call("echo build", shell=True, check=True),
            (
                call("echo lint", shell=True, check=True),
                [
                    call("echo unit", shell=True, check=True),
                    call("echo integration", shell=True, check=True),
                ],
            ),
            call("echo release", shell=True, check=True),
        ],
    )


def test_dry_run_prints_plan_without_running_commands(
    config_file: Path, run_command: Mock, capsys: pytest.CaptureFixture[str]
) -> None:
    execute_plan("test", dry_run=True)

    run_command.assert_not_called()
    assert_matches_order(
        capsys.readouterr().out.splitlines(),
        [
            "[build] $ echo build",
            "[test] $ echo unit",
            "[test] $ echo integration",
        ],
    )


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

    # Lint can run before the failure. No command may run after it.
    build = call("echo build", shell=True, check=True)
    lint = call("echo lint", shell=True, check=True)
    unit = call("echo unit", shell=True, check=True)
    assert run_command.call_args_list in ([build, unit], [build, lint, unit])
