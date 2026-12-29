import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from destin.cli import cli, main
from destin.errors import DestinError


@pytest.fixture
def config_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "local" / "destin.toml"
    path.parent.mkdir()
    path.write_text(
        """
[task.test]
run = "cargo test"
depends = "build"

[task.build]
run = "cargo build"

[task.lint]
run = "cargo clippy"
""",
        encoding="utf-8",
    )
    return path


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        ([], ["build", "test"]),
        (["test"], ["build", "test"]),
        (["build"], ["build"]),
        (["lint"], ["lint"]),
    ],
)
def test_prints_selected_plan(
    config_file: Path, args: list[str], expected: list[str]
) -> None:
    result = CliRunner().invoke(cli, args)
    assert result.exit_code == 0, result.exception
    assert result.output.splitlines() == expected


def test_empty_config_prints_nothing(config_file: Path) -> None:
    config_file.write_text("", encoding="utf-8")
    result = CliRunner().invoke(cli)
    assert result.exit_code == 0, result.exception
    assert result.output == ""


def test_help_without_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.exception
    assert "[TASK_NAME]" in result.output


def test_main_reports_unknown_task(
    config_file: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, "argv", ["destin", "missing"])
    with pytest.raises(SystemExit) as exc:
        main()

    output = capsys.readouterr()
    assert exc.value.code == DestinError("example").exit_code
    assert exc.value.code != 0
    assert output.out == ""
    assert output.err.strip() == "Error: Task 'missing' not defined."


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


def test_no_arguments_selects_first_declared_task(config_file: Path) -> None:
    config_file.write_text(
        """
[task.release]
run = "echo release"
depends = "test"

[task.lint]
run = "echo lint"

[task.test]
run = "echo test"
depends = "build"

[task.build]
run = "echo build"

[task.docs]
run = "echo docs"
""",
        encoding="utf-8",
    )

    result = CliRunner().invoke(cli, [])

    assert result.exit_code == 0, result.exception
    assert result.output.splitlines() == ["build", "test", "release"]
