from pathlib import Path

import pytest


@pytest.fixture
def config_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "destin.toml"
    path.write_text(
        """
[task.release]
run = "echo release"
depends = ["test", "lint"]

[task.test]
run = ["echo unit", "echo integration"]
depends = ["build"]

[task.lint]
run = "echo lint"
depends = ["build"]

[task.build]
run = "echo build"

[task.docs]
run = "echo docs"
""",
        encoding="utf-8",
    )
    return path
