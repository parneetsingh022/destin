import sys
from importlib.metadata import version
from pathlib import Path
from unittest.mock import Mock, call, create_autospec

import pytest
from click.testing import CliRunner

from destin import execute
from destin.cli import cli, main
from destin.errors import ExecutionError

from .helpers import assert_matches_order


@pytest.fixture
def run_command(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mocked = create_autospec(execute.subprocess.run)
    monkeypatch.setattr(execute.subprocess, "run", mocked)
    return mocked


@pytest.mark.parametrize("flag", ["-v", "--version"])
def test_version_prints_installed_version_and_exits(flag: str) -> None:
    result = CliRunner().invoke(cli, [flag], prog_name="destin")

    assert result.exit_code == 0, result.output
    assert result.output == f"destin {version('destin-cli')}\n"


def test_no_arguments_runs_first_declared_task_and_its_dependencies(
    config_file: Path, run_command: Mock
) -> None:
    result = CliRunner().invoke(cli, [])

    assert result.exit_code == 0, result.exception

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

    printed_commands = [line for line in result.output.splitlines() if line.strip()]
    assert_matches_order(
        printed_commands,
        [
            "[build] $ echo build",
            (
                "[lint] $ echo lint",
                ["[test] $ echo unit", "[test] $ echo integration"],
            ),
            "[release] $ echo release",
        ],
    )


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (
            ["--dry-run"],
            [
                "[build] $ echo build",
                (
                    ["[test] $ echo unit", "[test] $ echo integration"],
                    "[lint] $ echo lint",
                ),
                "[release] $ echo release",
            ],
        ),
        (
            ["--dry-run", "test"],
            ["[build] $ echo build", "[test] $ echo unit", "[test] $ echo integration"],
        ),
        (["--dry-run", "build"], ["[build] $ echo build"]),
        (["--dry-run", "lint"], ["[build] $ echo build", "[lint] $ echo lint"]),
    ],
)
def test_dry_run_prints_selected_commands_without_running_them(
    config_file: Path,
    run_command: Mock,
    args: list[str],
    expected: list[str | tuple[str | list[str], ...]],
) -> None:
    result = CliRunner().invoke(cli, args)

    assert result.exit_code == 0, result.exception
    assert_matches_order(result.output.splitlines(), expected)
    run_command.assert_not_called()


def test_empty_config_runs_nothing(config_file: Path, run_command: Mock) -> None:
    config_file.write_text("", encoding="utf-8")

    result = CliRunner().invoke(cli, [])

    assert result.exit_code == 0, result.exception
    assert result.output == ""
    run_command.assert_not_called()


def test_help_without_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(cli, ["--help"])

    assert result.exit_code == 0, result.exception
    assert "[TASK_NAME]" in result.output
    assert "--dry-run" in result.output


def test_main_reports_unknown_task(
    config_file: Path,
    run_command: Mock,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "argv", ["destin", "missing"])

    with pytest.raises(SystemExit) as exc:
        main()

    output = capsys.readouterr()
    assert exc.value.code == ExecutionError("Task 'missing' not defined.").exit_code
    assert exc.value.code != 0
    assert output.out == ""
    assert output.err.strip() == "Error: Task 'missing' not defined."
    run_command.assert_not_called()


def test_main_reports_usage_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["destin", "build", "extra"])

    with pytest.raises(SystemExit) as exc:
        main()

    output = capsys.readouterr()
    assert exc.value.code == 2
    assert output.out == ""
    assert "unexpected extra argument" in output.err.lower()
    assert "extra" in output.err
