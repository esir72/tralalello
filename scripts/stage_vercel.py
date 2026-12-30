"""Assemble a clean Vercel CLI project without credentials or working data."""

import json
import shutil
import tomllib
from pathlib import Path

root = Path(__file__).resolve().parents[1]
stage = root / ".local/tralalello"
stage.mkdir(parents=True, exist_ok=True)
for name in ("public", "kanban", "api"):
    directory = stage / name
    if directory.exists():
        if directory.resolve().parent != stage.resolve():
            raise ValueError(directory)
        shutil.rmtree(directory)
(stage / "api").mkdir()
shutil.copytree(root / "frontend/dist-vercel", stage / "public")
for source in (root / "backend/src/kanban").rglob("*.py"):
    dest = stage / source.relative_to(root / "backend/src")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)
shutil.copyfile(root / "infrastructure/vercel/index.py", stage / "api/index.py")
shutil.copyfile(root / "infrastructure/vercel/vercel.json", stage / "vercel.json")
shutil.copyfile(root / "infrastructure/vercel/uv.lock", stage / "uv.lock")
shutil.copyfile(root / "mcp-server/server.py", stage / "mcp_server.py")
deps = set()
for project in ("backend", "mcp-server"):
    data = tomllib.loads((root / project / "pyproject.toml").read_text())
    deps.update(data["project"]["dependencies"])
(stage / "pyproject.toml").write_text(
    '[project]\nname = "tralalello"\nversion = "1.0.0"\nrequires-python = ">=3.13,<3.14"\n'
    'dependencies = '
    + json.dumps(sorted(deps))
    + "\n"
)
(stage / ".vercelignore").write_text(".env*\n.venv/\n**/__pycache__/\n*.log\n")
