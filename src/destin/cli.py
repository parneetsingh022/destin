import sys
from pathlib import Path

from destin.config import load_config
from destin.errors import DestinError, ExitCode
from destin.planner import ExecutionPlan


def main() -> None:
    try:
        run()
    except DestinError as e:
        print(f"Error: {e}", file=sys.stderr)
        if e.__cause__:
            print(f"Caused by: {e.__cause__}", file=sys.stderr)
        sys.exit(e.exit_code)

    except KeyboardInterrupt:
        print("\nAborted.", file=sys.stderr)
        sys.exit(ExitCode.INTERRUPTED)


def run() -> None:
    config = load_config(Path("local/destin.toml"))
    start = next(iter(config.tasks.values()), None)

    if start is None:
        return

    plan = ExecutionPlan.from_config(config, start)

    for item in plan.tasks:
        print(item.name)
