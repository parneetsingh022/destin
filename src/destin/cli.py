from pathlib import Path

from destin.config import load_config
from destin.planner import ExecutionPlan


def main() -> None:
    config = load_config(Path("local/destin.toml"))
    start = next(iter(config.tasks.values()))
    plan = ExecutionPlan.from_config(config, start)

    for item in plan.tasks:
        print(item.name)
