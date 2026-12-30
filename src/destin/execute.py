import subprocess
from pathlib import Path

from destin.errors import ExecutionError

from .config import load_config
from .planner import ExecutionPlan


def execute_plan(task_name: str | None, dry_run: bool) -> None:
    config = load_config(Path("destin.toml"))

    start = (
        config.tasks.get(task_name)
        if task_name is not None
        else next(iter(config.tasks.values()), None)
    )

    if task_name is not None and start is None:
        raise ExecutionError(f"Task '{task_name}' not defined.")

    if start is None:
        return

    plan = ExecutionPlan.from_config(config, start)

    for task in plan.tasks:
        for command in task.commands:
            print(f"[{task.name}] $ {command}", flush=True)

            if not dry_run:
                subprocess.run(command, shell=True, check=True)
                print()
