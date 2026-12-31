import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Self, cast

from destin.errors import ConfigError


@dataclass(frozen=True, slots=True)
class Task:
    """Represents an executable automation task.

    Attributes:
        name: Unique identifier of the task.
        commands: Commands to execute sequentially.
        depends: Names of prerequisite tasks that must complete
            successfully before this task is executed. Defaults
            to an empty tuple.
    """

    name: str
    description: str | None
    commands: tuple[str, ...]
    depends: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Config:
    """Represents a full execution pipeline.

    Attributes:
        tasks: Task definitions indexed by their names.
    """

    tasks: Mapping[str, Task] = field(default_factory=dict[str, Task])

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "tasks",
            MappingProxyType(dict(self.tasks)),
        )

    @classmethod
    def empty(cls) -> Self:
        """Create an empty configuration."""
        return cls(tasks={})


def load_config(path: Path) -> Config:
    try:
        with path.open("rb") as f:
            data = tomllib.load(f)

    except OSError as e:
        raise ConfigError(f"Failed to read config file '{path}'.") from e
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        raise ConfigError(f"Invalid TOML in '{path}': {e}") from None

    return _parse_config(data)


def _parse_config(data: dict[str, object]) -> Config:
    raw_tasks = data.get("task", {})

    if not isinstance(raw_tasks, dict):
        raise ConfigError("Invalid 'task' section.")

    raw_tasks = cast(dict[str, object], raw_tasks)

    # tomllib.load() raises TOMLDecodeError if a task table is defined twice,
    # so task names are already unique here.
    tasks = {name: _parse_task(name, task) for name, task in raw_tasks.items()}

    return Config(tasks)


def _parse_task(name: str, data: object) -> Task:

    if not isinstance(data, dict):
        raise ConfigError(f"Invalid task definition: '{name}'.")

    data = cast(dict[str, object], data)

    commands = _parse_commands(name, data)
    depends = _parse_depends(name, data)
    description = _parse_description(name, data)

    return Task(name=name, description=description, commands=commands, depends=depends)


def _parse_commands(name: str, data: dict[str, object]) -> tuple[str, ...]:
    if "run" not in data:
        raise ConfigError(f"Task '{name}' is missing the required 'run' field.")

    commands = data["run"]

    if isinstance(commands, str):
        return (commands,)

    if isinstance(commands, list):
        items = cast(list[object], commands)

        if all(isinstance(item, str) for item in items):
            return cast(tuple[str, ...], tuple(items))

    raise ConfigError(f"Task '{name}': 'run' must be a string or a list of strings.")


def _parse_depends(name: str, data: dict[str, object]) -> tuple[str, ...]:

    # A task may have no dependencies, so the 'depends' field
    # is optional and defaults to an empty tuple.
    if "depends" not in data:
        return ()

    depends = data["depends"]

    if isinstance(depends, str):
        return (depends,)

    if isinstance(depends, list):
        items = cast(list[object], depends)

        if all(isinstance(item, str) for item in items):
            dependencies = cast(list[str], items)
            seen: set[str] = set()

            for dependency in dependencies:
                if dependency in seen:
                    raise ConfigError(
                        f"Task '{name}' lists dependency '{dependency}' more than once."
                    )
                seen.add(dependency)

            return tuple(dependencies)

    raise ConfigError(
        f"Task '{name}': 'depends' must be a string or a list of strings."
    )


def _parse_description(name: str, data: dict[str, object]) -> str | None:
    if "description" not in data:
        return None

    description = data["description"]

    if not isinstance(description, str):
        raise ConfigError(f"Task '{name}': 'description' must be a string.")

    return description
