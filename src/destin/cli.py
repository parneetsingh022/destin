from pathlib import Path

from destin.config import load_config


def main() -> None:
    config = load_config(Path("local/destin.toml"))

    for item in config.tasks:
        print(item)
