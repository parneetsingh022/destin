from pathlib import Path

import pytest

from destin.config import load_config
from destin.errors import ConfigError


def write_temp(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "path"

    path.write_text(content.strip(), encoding="utf-8")
    return path


def test_minimal_single_task(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.test]
        run = "echo 'hello'"
        """,
    )

    config = load_config(path)

    assert len(config.tasks) == 1
    assert config.tasks["test"].name == "test"
    assert config.tasks["test"].commands == ("echo 'hello'",)
    assert config.tasks["test"].depends == ()


def test_multiple_tasks(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.build]
        run = "cargo build"

        [task.test]
        run = "cargo test"
        """,
    )

    config = load_config(path)

    assert len(config.tasks) == 2
    assert config.tasks["build"].name == "build"
    assert config.tasks["build"].commands == ("cargo build",)
    assert config.tasks["test"].name == "test"
    assert config.tasks["test"].commands == ("cargo test",)


def test_run_as_list(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.check]
        run = ["cargo fmt", "cargo clippy", "cargo test"]
        """,
    )

    config = load_config(path)

    assert len(config.tasks) == 1
    assert config.tasks["check"].commands == (
        "cargo fmt",
        "cargo clippy",
        "cargo test",
    )


def test_dependency_as_string(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.build]
        run = "cargo build"

        [task.test]
        run = "cargo test"
        depends = "build"
        """,
    )

    config = load_config(path)

    assert config.tasks["test"].depends == ("build",)


def test_single_dependency_as_list(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.build]
        run = "cargo build"

        [task.test]
        run = "cargo test"
        depends = ["build"]
        """,
    )

    config = load_config(path)

    assert config.tasks["test"].depends == ("build",)


def test_multiple_dependencies(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.build]
        run = "cargo build"

        [task.test]
        run = "cargo test"

        [task.release]
        run = "cargo publish"
        depends = ["build", "test"]
        """,
    )

    config = load_config(path)

    assert config.tasks["release"].depends == ("build", "test")


def test_empty_dependencies(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.test]
        run = "cargo test"
        depends = []
        """,
    )

    config = load_config(path)

    assert config.tasks["test"].depends == ()


def test_missing_dependencies(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.test]
        run = "cargo test"
        """,
    )

    config = load_config(path)

    assert config.tasks["test"].depends == ()


def test_missing_run(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.test]
        depends = []
        """,
    )

    with pytest.raises(
        ConfigError,
        match="missing the required 'run' field",
    ):
        load_config(path)


def test_invalid_run_type(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.test]
        run = 123
        """,
    )

    with pytest.raises(
        ConfigError,
        match="'run' must be a string or a list of strings",
    ):
        load_config(path)


def test_invalid_run_list_element(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.test]
        run = ["cargo test", 123]
        """,
    )

    with pytest.raises(
        ConfigError,
        match="'run' must be a string or a list of strings",
    ):
        load_config(path)


def test_invalid_dependency_type(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.test]
        run = "cargo test"
        depends = true
        """,
    )

    with pytest.raises(
        ConfigError,
        match="'depends' must be a string or a list of strings",
    ):
        load_config(path)


def test_empty_file(tmp_path: Path) -> None:
    path = write_temp(tmp_path, "")

    config = load_config(path)

    assert config.tasks == {}


def test_missing_task_section(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [project]
        name = "example"
        """,
    )

    config = load_config(path)

    assert config.tasks == {}


def test_empty_task_section(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task]
        """,
    )

    config = load_config(path)

    assert config.tasks == {}


@pytest.mark.parametrize("invalid_task", ['"invalid"', "[]", "false"])
def test_invalid_task_section(tmp_path: Path, invalid_task: str) -> None:
    path = write_temp(tmp_path, f"task = {invalid_task}")

    with pytest.raises(ConfigError, match="Invalid 'task' section"):
        load_config(path)


def test_invalid_task_definition(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task]
        test = "not a table"
        """,
    )

    with pytest.raises(ConfigError, match="Invalid task definition: 'test'"):
        load_config(path)


def test_invalid_dependency_list_element(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.test]
        run = "cargo test"
        depends = ["build", 123]
        """,
    )

    with pytest.raises(
        ConfigError,
        match="'depends' must be a string or a list of strings",
    ):
        load_config(path)


def test_duplicate_dependency(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.build]
        run = "cargo build"

        [task.test]
        run = "cargo test"
        depends = ["build", "build"]
        """,
    )

    with pytest.raises(
        ConfigError,
        match="Task 'test' lists dependency 'build' more than once",
    ):
        load_config(path)


def test_invalid_utf8(tmp_path: Path) -> None:
    path = tmp_path / "destin.toml"
    path.write_bytes(b"\xff\xfe")

    with pytest.raises(ConfigError, match="Invalid TOML"):
        load_config(path)


def test_description_is_recorded_in_config(tmp_path: Path) -> None:
    path = write_temp(
        tmp_path,
        """
        [task.build]
        description="build rust project"
        run = "cargo build"

        [task.test]
        run = "cargo test"
        depends = "build"
        """,
    )

    config = load_config(path)

    assert config.tasks["build"].description == "build rust project"
    assert config.tasks["test"].description is None


@pytest.mark.parametrize("description", ["[]", "293", "false", '["first", "second"]'])
def test_invalid_description(tmp_path: Path, description: str) -> None:
    path = write_temp(
        tmp_path,
        f"""
        [task.build]
        description={description}
        run = "cargo build"
        """,
    )

    with pytest.raises(ConfigError, match="'description' must be a string"):
        load_config(path)
