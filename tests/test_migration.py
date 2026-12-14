import contextlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

from pegasus_bridge.cli import main


class MigrationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / "游戏原包"
        self.lib = self.root / "测试库"
        self.cfg = self.src / "Roms/GBA/metadata.pegasus.txt"
        self.cfg.parent.mkdir(parents=True)
        self.dest = self.lib / "roms/gba"
        self.number = 0

    def invoke(self, mode, *extra, rc=0, html=False):
        self.number += 1
        report = self.root / f"r{self.number}.{'html' if html else 'json'}"
        log = io.StringIO()
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            outcome = main(
                [
                    mode,
                    "--source",
                    str(self.src),
                    "--library",
                    str(self.lib),
                    "--report",
                    str(report),
                    *extra,
                ]
            )
        self.assertEqual(outcome, rc, log.getvalue())
        if not report.is_file():
            return log.getvalue()
        text = report.read_text(encoding="utf-8")
        return text if html else json.loads(text)

    def put(self, ref, content=b"sample"):
        p = self.cfg.parent / ref
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_bytes(content)
        return p

    def test_legacy_zip_chinese_media_and_idempotence(self):
        self.cfg.write_text(
            "collection: GBA\ngame: 岛 & 湖\nfile: roms\\001.zip\n"
            "description: 第一行\n  第二行\npublisher: 出版社\n",
            encoding="gb18030",
        )
        with zipfile.ZipFile(self.put("roms/001.zip"), "w") as z:
            z.writestr("../../unsafe.gba", b"cartridge")
            z.writestr("manual.txt", b"excluded")
        self.put("media/001/boxFront.jpg", b"jpeg")
        self.put("media/001/video.mp4")
        self.assertEqual(self.invoke("plan")["counts"], {"ready": 1})
        self.assertFalse(self.lib.exists())
        self.assertEqual(self.invoke("apply")["counts"], {"done": 1})
        self.assertEqual((self.dest / "岛 & 湖.gba").read_bytes(), b"cartridge")
        xml = self.dest / "gamelist.xml"
        original = xml.read_bytes()
        el = ET.fromstring(original).find("game")
        self.assertEqual(el.findtext("desc"), "第一行\n第二行")
        self.assertEqual((self.dest / el.findtext("cover")).read_bytes(), b"jpeg")
        self.assertFalse(list(self.lib.rglob("*.mp4")))
        self.assertFalse(list(self.root.rglob("unsafe.gba")))
        self.assertEqual(self.invoke("apply")["counts"], {"same": 1})
        self.assertEqual(xml.read_bytes(), original)

    def test_bad_references_are_diagnostic_only(self):
        original = (
            "game: A\nfile: ../bad.gba\ngame: B\nfile: missing.gba\n"
            "game: C\nfile: C:\\test.gba\ngame: D\ninvalid\nfile: one.gba\n"
            "game: E\nfile: one.gba\nlaunch: rm -rf /\nassets.box_front: unknown.png"
        )
        self.cfg.write_text(original, encoding="utf-8")
        self.put("one.gba")
        r = self.invoke("apply")
        self.assertEqual(r["counts"], {"skip": 4, "done": 1})
        self.assertIn("封面配置", r["items"][-1]["notes"][0])
        self.assertEqual(self.cfg.read_text(encoding="utf-8"), original)

    def test_multidisc_and_bad_playlist(self):
        self.cfg = self.src / "Roms/SS/metadata.txt"
        self.put(
            "metadata.txt",
            b"game: Good\nfiles:\n  discs/game.m3u\n  discs/2.chd\ngame: Bad\nfile: broken.m3u\n",
        )
        self.put("discs/game.m3u", b"#EXTM3U\n1.cue\n2.chd\n")
        self.put("discs/1.cue", b'FILE "track 1.bin" BINARY\n')
        self.put("discs/track 1.bin")
        self.put("discs/2.chd")
        self.put("media/discs/boxFront.png")
        self.put("broken.m3u", b"missing.chd")
        self.assertEqual(self.invoke("apply")["counts"], {"done": 1, "skip": 1})
        game = self.lib / "roms/saturn/Good"
        self.assertEqual({p.name for p in game.iterdir()}, {"game.m3u", "1.cue", "2.chd", "track 1.bin"})
        self.assertFalse((game.parent / "Bad").exists())
        self.assertEqual(len(list((game.parent / "covers").glob("*.png"))), 1)

    def test_preserve_existing_metadata_and_backup(self):
        self.put(self.cfg.name, b"game: A\nfile: one.gba\ngame: B\nfile: two.gba")
        self.put("one.gba")
        self.put("two.gba")
        self.dest.mkdir(parents=True)
        xml = self.dest / "gamelist.xml"
        original = b"<gameList><!--keep--><game><path>./A.gba</path><custom>1</custom></game></gameList>"
        xml.write_bytes(original)
        self.invoke("apply")
        self.assertEqual(len(ET.parse(xml).findall("game")), 2)
        self.assertIn(b"<!--keep-->", xml.read_bytes())
        self.assertEqual(ET.parse(xml).findtext("game/custom"), "1")
        self.assertEqual(next((self.lib / ".pegasus-backups").rglob("*.xml")).read_bytes(), original)

    def test_same_size_different_bytes(self):
        self.put(self.cfg.name, b"game: A\nfile: one.gba")
        self.put("one.gba", b"new")
        self.dest.mkdir(parents=True)
        target = self.dest / "A.gba"
        target.write_bytes(b"old")
        self.assertEqual(self.invoke("apply", rc=3)["counts"], {"error": 1})
        self.assertEqual(target.read_bytes(), b"old")

    def test_bad_target_xml_untouched(self):
        self.put(self.cfg.name, b"game: A\nfile: one.gba")
        self.put("one.gba")
        self.dest.mkdir(parents=True)
        xml = self.dest / "gamelist.xml"
        xml.write_bytes(b"<broken>")
        self.assertTrue(self.invoke("apply", rc=3)["issues"])
        self.assertEqual(xml.read_bytes(), b"<broken>")

    def test_zip_ambiguity_and_cheat(self):
        self.put(self.cfg.name, b"game: A\nfile: two.zip\ngame: B\nfile: good.gba")
        with zipfile.ZipFile(self.put("two.zip"), "w") as z:
            z.writestr("a.gba", b"A")
            z.writestr("b.gba", b"B")
        self.put("good.gba")
        self.put("good.cht")
        self.assertEqual(
            self.invoke("apply", "--cheats", "--no-metadata")["counts"], {"skip": 1, "done": 1}
        )
        self.assertTrue((self.dest / "B/cheat/good.cht").is_file())
        self.assertFalse((self.dest / "gamelist.xml").exists())

    def test_html_is_escaped_and_platform_filter(self):
        self.put(self.cfg.name, b"game: <script>alert(1)</script>\nfile: test.gba")
        self.put("test.gba")
        self.put("../NES/metadata.txt", b"game: NO-NES\nfile: none.nes")
        html = self.invoke("plan", "--platform", "gba", html=True)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>alert", html)
        self.assertNotIn("NO-NES", html)

    def test_deny_nested_target_and_report_in_source(self):
        self.lib = self.src / "out"
        self.assertIn("重叠", self.invoke("plan", rc=2))
        self.lib = self.root / "out"
        self.assertIn("之外", self.invoke("plan", "--report", str(self.src / "bad.json"), rc=2))
        self.assertFalse((self.src / "bad.json").exists())

    def test_deny_symlink(self):
        self.put(self.cfg.name, b"game: A\nfile: unsafe.gba")
        target = self.root / "other.gba"
        target.write_bytes(b"other")
        try:
            (self.cfg.parent / "unsafe.gba").symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        self.assertEqual(self.invoke("plan")["counts"], {"skip": 1})

    def test_space_check_and_lock(self):
        self.put(self.cfg.name, b"game: A\nfile: one.gba")
        self.put("one.gba")
        with patch("pegasus_bridge.cli.space", return_value=1):
            self.assertIn("空间不足", self.invoke("apply", rc=2)["issues"][0])
        self.assertFalse(self.lib.exists())
        self.lib.mkdir()
        lock = self.lib / ".pegasus-bridge.lock"
        lock.write_bytes(b"other process")
        self.invoke("apply", rc=2)
        self.assertEqual(lock.read_bytes(), b"other process")

    def test_unknown_platform_and_override(self):
        self.cfg = self.src / "Roms/我的收藏/metadata.txt"
        self.put("metadata.txt", b"game: Game\nfile: 001.chd")
        self.put("001.chd")
        self.assertEqual(self.invoke("plan")["counts"], {"skip": 1})
        self.invoke("apply", "--map", "我的收藏=ps2")
        self.assertTrue((self.lib / "roms/ps2/Game.chd").exists())

    def test_exact_title_and_explicit_firmware(self):
        self.put(self.cfg.name, b"game: A\nfile: one.gba\ngame: AA\nfile: two.gba")
        self.put("one.gba")
        self.put("two.gba")
        self.put("../../bios/gba.bin", b"firmware")
        data = self.invoke("apply", "--title", "A", "--bios", "gba=bios/gba.bin")
        self.assertEqual(data["counts"], {"done": 2})
        self.assertEqual((self.lib / "bios/gba/gba.bin").read_bytes(), b"firmware")
        self.assertTrue((self.dest / "A.gba").exists())
        self.assertFalse((self.dest / "AA.gba").exists())
        self.assertEqual(len(ET.parse(self.dest / "gamelist.xml").findall("game")), 1)
