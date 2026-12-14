"""All test archives contain invented byte strings, never game data."""

import hashlib
import io
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

from pegasus_bridge.arcade import Arcade


def chip(name, data, **attrs):
    attrs.setdefault("sha1", hashlib.sha1(data, usedforsecurity=False).hexdigest())
    params = " ".join(f'{key}="{value}"' for key, value in attrs.items())
    return f'<rom name="{name}" size="{len(data)}" crc="{zlib.crc32(data):08x}" {params}/>'


class ArcadeTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.archive("mini.zip", {"mini.bin": b"mini"})

    def archive(self, name, entries):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for n, data in entries.items():
                z.writestr(n, data)
        return path

    def index(self, xml, header=""):
        dat = self.root / "core.xml"
        dat.write_text(
            f"<datafile><header><name>{header}</name></header>{xml}</datafile>", encoding="utf-8"
        )
        return Arcade(dat, [self.root])

    def single(self, *chips, **kwargs):
        return self.index(
            '<game name="mini">' + chip("mini.bin", b"mini") + "".join(chips) + "</game>", **kwargs
        )

    def build(self, arcade):
        plan = arcade.plan(self.source)
        stream = io.BytesIO()
        arcade.build(plan, stream)
        self.assertLessEqual(len(stream.getvalue()), plan.size)
        stream.seek(0)
        with zipfile.ZipFile(stream) as output:
            self.assertIsNone(output.testzip())
            return {k: output.read(k) for k in output.namelist()}

    def test_split_clone_parent_bios_and_optional(self):
        before = self.source.read_bytes()
        self.archive("donors/parent.ZIP", {"other-name": b"shared", "parent": b"wrong"})
        self.archive("bios.zip", {"bios": b"bios"})
        arcade = self.index(f"""
            <game name="firmware" isbios="yes">{chip("firmware", b"bios")}</game>
            <game name="parent" romof="firmware">
                {chip("program", b"wrong")}{chip("common", b"shared")}
            </game>
            <game name="mini" cloneof="parent" romof="parent">
                {chip("program", b"mini")}{chip("common", b"shared", merge="common")}
                {chip("spare", b"spare", optional="yes")}
                <rom name="unknown" status="nodump"/>
            </game>
        """)
        plan = arcade.plan(self.source)
        self.assertEqual(plan.name, "mini.zip")
        self.assertIn("补入 2", plan.notes[-1])
        self.assertEqual(
            self.build(arcade), {"program": b"mini", "common": b"shared", "firmware": b"bios"}
        )
        out1, out2 = io.BytesIO(), io.BytesIO()
        arcade.build(plan, out1)
        arcade.build(plan, out2)
        self.assertEqual(out1.getvalue(), out2.getvalue())
        self.assertEqual(self.source.read_bytes(), before)

    def test_verified_pgm_pal_exception_is_narrow(self):
        pal = '<rom name="pal.u7" size="279" crc="bfa23d78"/>'
        self.assertEqual(self.build(self.single(pal, header="FinalBurn Neo")), {"mini.bin": b"mini"})
        for xml, header in [(pal, "other"), (pal.replace("279", "278"), "FinalBurn Neo")]:
            with self.assertRaisesRegex(ValueError, "pal.u7"):
                self.single(xml, header=header).plan(self.source)

    def test_family_hints(self):
        self.assertEqual(self.single(header="FinalBurn Neo").family, "fbneo")
        self.assertEqual(self.single(header="MAME 0.1").family, "mame")
        self.assertIsNone(self.single().family)
        path = self.root / "mame.xml"
        path.write_text('<mame><machine name="mini"/></mame>', encoding="utf-8")
        self.assertEqual(Arcade(path, []).family, "mame")

    def test_device_rom_and_bios_variant(self):
        self.archive("parts.zip", {"board": b"board", "base": b"base"})
        arcade = self.index(f"""
            <machine name="mini">
                <biosset name="other"/><biosset name="base" default="yes"/>
                {chip("other", b"alternate", bios="other")}{chip("default", b"base", bios="base")}
                {chip("mini", b"mini")}<device_ref name="board"/>
            </machine>
            <machine name="board" isdevice="yes">{chip("board", b"board")}</machine>
        """)
        self.assertEqual(self.build(arcade), {"mini": b"mini", "board": b"board", "default": b"base"})

    def test_merged_and_modified(self):
        self.archive("mini.zip", {"mini.bin": b"mini", "variant/program": b"different"})
        self.assertEqual(self.build(self.single()), {"mini.bin": b"mini"})
        self.archive("mini.zip", {"mini.bin": b"modified", "shared": b"shared"})
        self.archive("other.zip", {"mini.bin": b"mini"})
        with self.assertRaisesRegex(ValueError, "改版"):
            self.single(chip("shared", b"shared")).plan(self.source)

    def test_missing_mismatched_and_ambiguous(self):
        for item in (
            chip("required", b"missing"),
            '<disk name="disk"/>',
            '<device_ref name="missing"/>',
            chip("MINI.BIN", b"conflict"),
            chip("../x", b"mini"),
            chip("z:other", b"mini"),
            '<rom name="required" size="4"/>',
        ):
            with self.subTest(item=item), self.assertRaises(ValueError):
                self.single(item).plan(self.source)
        for attr in ('romof="absent"', 'romof="mini"', 'isbios="yes"', 'isdevice="yes"'):
            with self.subTest(attr=attr), self.assertRaises(ValueError):
                self.index(f'<game name="mini" {attr}>{chip("mini", b"mini")}</game>').plan(self.source)
        with self.assertRaises(ValueError):
            self.index('<game name="other"/>').plan(self.source)
        with self.assertRaises(ValueError):
            self.single().plan(self.root / "mini.7z")
        with self.assertRaises(ValueError):
            self.index("invalid")
        with self.assertRaises(ValueError):
            self.index("<game>")

    def test_corrupt_donors_and_archive_traversal(self):
        (self.root / "junk.zip").write_bytes(b"invalid")
        self.archive("unsafe.zip", {"../malicious": b"bad"})
        self.archive("ambiguous.zip", {"item": b"one", "ITEM": b"two"})
        arcade = self.single()
        self.assertEqual(len(arcade.warnings), 3)
        self.assertEqual(self.build(arcade), {"mini.bin": b"mini"})
        self.archive("mini.zip", {"../data": b"mini"})
        with self.assertRaises(ValueError):
            self.single().plan(self.source)

    def test_verify_payload_after_scan(self):
        arcade = self.index('<game name="mini">' + chip("mini.bin", b"mini", sha1="1" * 40) + "</game>")
        with self.assertRaisesRegex(ValueError, "校验失败"):
            self.build(arcade)
        arcade = self.single()
        plan = arcade.plan(self.source)
        self.archive("mini.zip", {"mini.bin": b"changed"})
        with self.assertRaisesRegex(ValueError, "变化"):
            arcade.build(plan, io.BytesIO())
        self.source.write_bytes(b"truncated")
        with self.assertRaises(ValueError):
            arcade.build(plan, io.BytesIO())

    def test_payload_corruption_with_unchanged_directory(self):
        with zipfile.ZipFile(self.source, "w", zipfile.ZIP_STORED) as z:
            z.writestr("mini.bin", b"mini")
        arcade = self.single()
        plan = arcade.plan(self.source)
        self.source.write_bytes(self.source.read_bytes().replace(b"miniPK", b"bad!PK", 1))
        with self.assertRaises(ValueError):
            arcade.build(plan, io.BytesIO())


if __name__ == "__main__":
    unittest.main()
