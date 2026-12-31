# Destin
A simple, cross-platform task runner for workflows defined in TOML.

## Quick start

Create a `destin.toml` file in your project root. This example uses Ruff and pytest:

```toml
[task.check]
depends = ["lint", "test"]
run = "echo All checks passed"

[task.lint]
run = "uv run ruff check ."

[task.test]
run = "uv run pytest"
```

Run `destin` from the project root. Destin selects `check` because it appears
first in the file. Once `lint` and `test` both succeed, `check` prints
`All checks passed`. To run just the tests, use `destin test`.

## CLI

```text
destin [OPTIONS] [TASK_NAME]
```

`TASK_NAME` is optional. If you omit it, Destin selects the first task in
`destin.toml`.

| Option | Description |
| --- | --- |
| `--dry-run` | Print the commands for the selected task and its dependencies without running them. |
| `-v`, `--version` | Print the installed version and exit. |
| `--help` | Show usage and available options. |

For example, `destin --dry-run test` previews the test task.

## Installation

Destin requires Python 3.12 or later. Install it with uv or pipx:

```sh
uv tool install destin-cli
```

```sh
pipx install destin-cli
```

To install Destin in an active virtual environment using pip:

```sh
python -m pip install destin-cli
```

Verify the installation with `destin --version`.