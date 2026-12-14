"""Exercise the public CLI against a tiny synthetic Pegasus arcade layout."""

import contextlib
import hashlib
import io
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path

from pegasus_bridge.cli import main


class ArcadeFlowTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.source = root / "Pegasus G"
        self.library = root / "library"
        self.data = root / "data"
        games = self.source / "Roms" / "FBNEO ACT"
        system = self.source / "RetroArch" / "system" / "fbneo"
        for folder in (games, system, self.data):
            folder.mkdir(parents=True)
        self.config = games / "metadata.pegasus.txt"
        self.config.write_text(
            "collection: FBNEO ACT\n\ngame: 测试街机\nfile: mini.zip\n", encoding="utf-8"
        )
        self.dat = self.data / "fbneo.dat"
        self.game = games / "mini.zip"
        self.bios = system / "board.zip"
        self.parent = games / "parent.zip"
        with zipfile.ZipFile(self.game, "w") as z:
            z.writestr("program", b"child")
        with zipfile.ZipFile(self.parent, "w") as z:
            z.writestr("program", b"parent")
            z.writestr("artwork", b"shared")
        with zipfile.ZipFile(self.bios, "w") as z:
            z.writestr("bios", b"firmware")

        def rom(name, data):
            return f'<rom name="{name}" size="{len(data)}" crc="{zlib.crc32(data):08x}"/>'

        self.dat.write_text(
            f"""
            <datafile>
              <header><name>FinalBurn Neo</name></header>
              <game name="board" isbios="yes">{rom("bios", b"firmware")}</game>
              <game name="parent" romof="board">
                {rom("program", b"parent")}{rom("tiles", b"shared")}
              </game>
              <game name="mini" cloneof="parent" romof="parent">
                {rom("program", b"child")}{rom("tiles", b"shared")}
              </game>
            </datafile>
        """,
            encoding="utf-8",
        )

    def invoke(self, command, run, *, expected=0, extra=()):
        report = self.data / f"{run}.json"
        console = io.StringIO()
        with contextlib.redirect_stdout(console), contextlib.redirect_stderr(console):
            code = main(
                [
                    command,
                    "--source",
                    str(self.source),
                    "--library",
                    str(self.library),
                    "--platform",
                    "fbneo",
                    "--dat",
                    str(self.dat),
                    "--report",
                    str(report),
                    *extra,
                ]
            )
        self.assertEqual(code, expected, console.getvalue())
        self.assertTrue(report.is_file(), console.getvalue())
        return json.loads(report.read_text(encoding="utf-8-sig"))

    def test_plan_apply_and_repeat(self):
        originals = {p: p.read_bytes() for p in self.source.rglob("*") if p.is_file()}
        plan = self.invoke("plan", "preview")
        self.assertEqual(plan["counts"], {"ready": 1})
        self.assertIn("补入 2", json.dumps(plan, ensure_ascii=False))
        self.assertFalse(self.library.exists())
        copied = self.invoke("apply", "first")
        self.assertEqual(copied["counts"], {"done": 1})
        folder = self.library / "roms" / "fbneo"
        outputs = list(folder.rglob("*.zip"))
        self.assertEqual([p.name for p in outputs], ["mini.zip"])
        output = outputs[0]
        with zipfile.ZipFile(output) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(
                {name: archive.read(name) for name in archive.namelist()},
                {"program": b"child", "tiles": b"shared", "bios": b"firmware"},
            )
        before = output.read_bytes(), output.stat().st_mtime_ns
        repeat = self.invoke("apply", "repeat")
        self.assertEqual(repeat["counts"], {"same": 1})
        self.assertEqual(repeat["estimated_new_bytes"], 0)
        self.assertEqual(
            repeat["items"][0]["parts"][0]["sha256"], hashlib.sha256(output.read_bytes()).hexdigest()
        )
        self.assertEqual(list(folder.rglob("*.zip")), outputs)
        self.assertEqual((output.read_bytes(), output.stat().st_mtime_ns), before)
        entries = ET.parse(folder / "gamelist.xml").findall("game")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].findtext("name"), "测试街机")
        self.assertEqual(entries[0].findtext("path"), "./" + output.parent.name)
        self.assertEqual({p: p.read_bytes() for p in self.source.rglob("*") if p.is_file()}, originals)

    def test_missing_bios_then_add_donor(self):
        shared = self.data / "extra"
        shared.mkdir()
        self.bios.rename(shared / "system.zip")
        skipped = self.invoke("apply", "no-bios", expected=2)
        self.assertEqual(skipped["counts"], {"skip": 1})
        self.assertIn("bios", skipped["items"][0]["notes"][-1])
        self.assertFalse(self.library.exists())
        repaired = self.invoke("apply", "with-bios", extra=["--donor", str(shared)])
        self.assertEqual(repaired["counts"], {"done": 1})

    def test_existing_archive_conflict(self):
        self.invoke("apply", "import")
        target = next(self.library.rglob("mini.zip"))
        with zipfile.ZipFile(target, "w") as archive:
            archive.writestr("program", b"different version")
        before = target.read_bytes()
        report = self.invoke("apply", "conflict", expected=3)
        self.assertEqual(report["counts"], {"error": 1})
        self.assertEqual(target.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
