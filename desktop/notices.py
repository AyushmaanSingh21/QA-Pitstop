"""Collect attribution files from the exact installed distributions for packaging."""
import json
import shutil
import sys
from importlib.metadata import distributions
from pathlib import Path

root = Path(__file__).resolve().parent.parent
destination = root / "desktop/runtime/notices"
destination.mkdir(parents=True, exist_ok=True)
shutil.copy2(Path(sys.base_prefix) / "LICENSE.txt", destination / "Python-LICENSE.txt")
for dist in distributions():
    for relative in dist.files or []:
        if relative.name.lower().startswith(("license", "copying", "notice")):
            source = Path(dist.locate_file(relative))
            if source.is_file():
                folder = destination / "python" / dist.metadata["Name"] / str(dist.version)
                folder.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, folder / relative.name)
lock = json.loads((root / "package-lock.json").read_text())
for name, item in lock["packages"].items():
    if not name or (item.get("dev") and name != "node_modules/axe-core"):
        continue
    for source in (root / name).glob("*"):
        if source.is_file() and source.name.lower().startswith(("license", "ofl", "copying", "notice")):
            folder = destination / "frontend" / name
            folder.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, folder / source.name)
