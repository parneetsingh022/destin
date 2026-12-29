import sys
from pathlib import Path

import click

from destin.config import load_config
from destin.errors import DestinError, ExitCode
from destin.planner import ExecutionPlan


@click.command()
@click.argument("task_name", required=False)
def cli(task_name: str | None) -> None:
    """Automate project workflows with tasks defined in TOML.

    Omit TASK_NAME to select the first task in the configuration.
    """
    execute_task(task_name)


def main() -> None:
    try:
        cli(standalone_mode=False)
    except DestinError as e:
        label = click.style("Error:", fg="red", bold=True)
        click.echo(f"{label} {e}", err=True)
        if e.__cause__:
            click.echo(f"Caused by: {e.__cause__}", file=sys.stderr)
        sys.exit(e.exit_code)
    except click.ClickException as e:
        e.show()
        sys.exit(e.exit_code)
    except KeyboardInterrupt:
        click.echo("\nAborted.", file=sys.stderr)
        sys.exit(ExitCode.INTERRUPTED)


def execute_task(task_name: str | None) -> None:
    config = load_config(Path("local/destin.toml"))

    start = (
        config.tasks.get(task_name)
        if task_name is not None
        else next(iter(config.tasks.values()), None)
    )

    if task_name is not None and start is None:
        raise DestinError(f"Task '{task_name}' not defined.")

    if start is None:
        return

    plan = ExecutionPlan.from_config(config, start)

    for item in plan.tasks:
        print(item.name)
