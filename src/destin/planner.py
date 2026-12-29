from collections import deque
from dataclasses import dataclass
from typing import Self

from destin.config import Config, Task
from destin.errors import PlannerError


@dataclass(frozen=True, slots=True)
class ExecutionPlan:
    tasks: tuple[Task, ...]

    @classmethod
    def from_config(cls, config: Config, start: Task) -> Self:
        """Build an execution plan for the requested task and its prerequisites.

        The plan includes `start` and all its direct and indirect prerequisites,
        with each prerequisite ordered before the tasks that depend on it.

        Args:
            config: Pipeline configuration used to look up prerequisite tasks.
            start: Task requested for execution.
        """

        required = _collect_required(config, start.name)
        dependents = _get_dependents(config, required)
        in_degree = _get_in_degree(config, required)

        queue: deque[str] = deque(name for name in required if in_degree[name] == 0)
        plan: list[Task] = []

        while queue:
            name = queue.popleft()
            plan.append(config.tasks[name])

            for dependent in dependents[name]:
                in_degree[dependent] -= 1

                if in_degree[dependent] == 0:
                    queue.append(dependent)

        if len(plan) != len(required):
            raise PlannerError("Task dependencies contain a cycle.")

        return cls(tasks=tuple(plan))


def _collect_required(config: Config, start_name: str) -> set[str]:
    if start_name not in config.tasks:
        raise PlannerError(f"Start task '{start_name}' is not defined in config.")

    required: set[str] = set()
    stack: list[str] = [start_name]

    while stack:
        name = stack.pop()
        if name in required:
            continue
        required.add(name)

        for dep in config.tasks[name].depends:
            if dep not in config.tasks:
                raise PlannerError(f"Task '{name}' depends on undefined task '{dep}'.")
            if dep not in required:
                stack.append(dep)

    return required


def _get_dependents(config: Config, required: set[str]) -> dict[str, set[str]]:
    dependents: dict[str, set[str]] = {name: set() for name in required}

    for name in required:
        for dependency in config.tasks[name].depends:
            dependents[dependency].add(name)

    return dependents


def _get_in_degree(config: Config, required: set[str]) -> dict[str, int]:
    return {name: len(config.tasks[name].depends) for name in required}
