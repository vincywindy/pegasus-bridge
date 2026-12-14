"""Exercise the packaged executable or a local Docker image with invented bytes."""

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as folder:
    root = Path(folder)
    src, lib, data = root / "input", root / "out", root / "data"
    for d in (src / "Roms" / "GBA", lib, data):
        d.mkdir(parents=True)
    (src / "Roms/GBA/metadata.pegasus.txt").write_text(
        "collection: GBA\ngame: 星空航线\nfile: demo.gba\n", encoding="utf-8"
    )
    (src / "Roms/GBA/demo.gba").write_bytes(b"this is a test")
    if sys.argv[1] == "--docker":
        cmd = [
            "docker",
            "run",
            "--rm",
            "--network=none",
            "--read-only",
            "--tmpfs",
            "/tmp",
            "--user",
            f"{os.getuid()}:{os.getgid()}",
            "-v",
            f"{src}:/source:ro",
            "-v",
            f"{lib}:/library",
            "-v",
            f"{data}:/data",
            "pegasus-bridge:1",
        ]
        flags = []
    else:
        cmd = [str(Path(sys.argv[1]).resolve())]
        flags = ["--source", str(src), "--library", str(lib)]
    for i, mode in enumerate(("plan", "apply", "apply")):
        name = f"{i}.json"
        report = data / name
        report_arg = str(report) if flags else f"/data/{name}"
        subprocess.run([*cmd, mode, *flags, "--report", report_arg], check=True)
        result = json.loads(report.read_text(encoding="utf-8"))
        assert result["counts"] == [{"ready": 1}, {"done": 1}, {"same": 1}][i], result
        if i == 0:
            assert not any(lib.iterdir())
    assert (lib / "roms/gba/星空航线.gba").read_bytes() == b"this is a test"
    assert (lib / "roms/gba/gamelist.xml").is_file()
