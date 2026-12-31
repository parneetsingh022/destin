import sys

import click

from .errors import DestinError, ExitCode
from .execute import execute_plan


@click.command()
@click.argument("task_name", required=False)
@click.version_option(
    None,
    "-v",
    "--version",
    package_name="destin-cli",
    message="%(prog)s %(version)s",
)
@click.option("--dry-run", is_flag=True, help="Print commands without running them.")
def cli(task_name: str | None, dry_run: bool) -> None:
    """Automate project workflows with tasks defined in TOML.

    Omit TASK_NAME to select the first task in the configuration.
    """
    execute_plan(task_name, dry_run)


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
