import pytest

from destin.config import Config, Task
from destin.errors import PlannerError
from destin.planner import ExecutionPlan


def make_task(name: str, *depends: str) -> Task:
    return Task(
        name=name, commands=(f"echo {name}",), description=None, depends=depends
    )


def make_config(*tasks: Task) -> Config:
    return Config(tasks={task.name: task for task in tasks})


def test_start_without_dependencies() -> None:
    start = make_task("lint")
    config = make_config(make_task("build"), start)

    assert ExecutionPlan.from_config(config, start).tasks == (start,)


def test_transitive_dependencies() -> None:
    build = make_task("build")
    test = make_task("test", "build")
    release = make_task("release", "test")
    config = make_config(release, test, build)

    assert ExecutionPlan.from_config(config, release).tasks == (build, test, release)


def test_shared_dependency_runs_once() -> None:
    build = make_task("build")
    lint = make_task("lint", "build")
    test = make_task("test", "build")
    release = make_task("release", "lint", "test")
    config = make_config(release, lint, test, build)

    tasks = ExecutionPlan.from_config(config, release).tasks

    assert len(tasks) == 4
    assert tasks[0] == build
    assert set(tasks[1:3]) == {lint, test}
    assert tasks[3] == release


def test_undefined_start() -> None:
    with pytest.raises(PlannerError, match="Start task 'test' is not defined"):
        ExecutionPlan.from_config(make_config(), make_task("test"))


def test_release_with_overlapping_dependency_chains() -> None:
    release = make_task("release", "package", "integration", "lint")
    config = make_config(
        release,
        make_task("deploy", "release"),
        make_task("package", "backend", "frontend"),
        make_task("integration", "backend", "database"),
        make_task("lint", "schema"),
        make_task("backend", "schema", "toolchain"),
        make_task("frontend", "toolchain"),
        make_task("database", "schema"),
        make_task("schema"),
        make_task("toolchain"),
    )

    tasks = ExecutionPlan.from_config(config, release).tasks
    position = {task.name: index for index, task in enumerate(tasks)}

    assert position.keys() == config.tasks.keys() - {"deploy"}
    assert len(tasks) == len(position), "A shared prerequisite appeared more than once"
    for task in tasks:
        for dependency in task.depends:
            assert position[dependency] < position[task.name], (
                f"{dependency} must precede {task.name}"
            )
