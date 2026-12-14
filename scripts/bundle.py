"""Check tracked source files or package the native binary and deployment docs."""

import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

if sys.argv[1:] == ["--check-source"]:
    # GitHub automatically includes source archives for the tagged tree.
    blocked = (
        ".mp4", ".m4v", ".mov", ".mkv", ".avi", ".webm", ".wmv", ".flv",
        ".mpg", ".mpeg", ".m2ts", ".mts", ".ts", ".ogv", ".3gp", ".rmvb",
        ".srt", ".vtt", ".ass", ".ssa", ".sub", ".sbv", ".ttml", ".smi",
        ".scc", ".dfxp", ".sup", ".lrc",
    )
    tracked = subprocess.check_output(["git", "ls-files", "-z"]).decode("utf-8", "replace")
    rejected = [name for name in tracked.split("\0") if name.lower().endswith(blocked)]
    if rejected:
        raise SystemExit(f"Remove video and subtitle files from the Git index: {rejected!r}")
    sys.exit(0)

label = sys.argv[1]
artifacts = Path("artifacts")
artifacts.mkdir(exist_ok=True)
win = label.startswith("windows")
files = [
    Path("dist/pegasus-bridge" + (".exe" if win else "")),
    Path("README.md"),
    Path("LICENSE"),
    Path("deploy.py"),
    Path("docs/guide.md"),
    Path("docs/design.md"),
    Path("docs/arcade.md"),
    Path("docs/lulu.md"),
    *Path("docs/images").glob("*.svg"),
    *Path("docs/images").glob("romm-*.jpg"),
    *Path("docs/images").glob("android-*.jpg"),
    *Path("docs/images").glob("*.png"),
    Path("docs/images/lulu.js"),
    Path("examples/reports/plan.html"),
    Path("examples/reports/apply.html"),
    Path("compose.yaml"),
    Path(".env.example"),
    Path("Dockerfile"),
    Path(".dockerignore"),
    Path("examples/romm/compose.yaml"),
    Path("examples/romm/.env.example"),
    *Path("pegasus_bridge").glob("*.py"),
]
for file in files:
    if file.is_symlink() or not file.is_file():
        raise SystemExit(f"Expected a regular file: {file}")

base = artifacts / ("pegasus-bridge-" + label)
if win:
    with zipfile.ZipFile(base.with_suffix(".zip"), "w", zipfile.ZIP_DEFLATED) as archive:
        for f in files:
            archive.write(f, f.name if f.parent.name == "dist" else f.as_posix())
else:
    with tarfile.open(base.with_suffix(".tar.gz"), "w:gz") as archive:
        for f in files:
            archive.add(f, f.name if f.parent.name == "dist" else f.as_posix(), recursive=False)
