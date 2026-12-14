"""Offline arcade ZIP rebuilder. The DAT specifies every output member."""

from __future__ import annotations

import hashlib
import os
import re
import stat
import struct
import xml.etree.ElementTree as ET
import zipfile
import zlib
from collections import defaultdict
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, NamedTuple

_CHIP_LIMIT = 512 * 1024**2
_SET_LIMIT = 2 * 1024**3
_ZIP_ERRORS = (
    zipfile.BadZipFile,
    zipfile.LargeZipFile,
    EOFError,
    IndexError,
    RuntimeError,
    struct.error,
    zlib.error,
)
_WINDOWS_DEVICE = re.compile(
    r"(?:con|prn|aux|nul|conin\$|conout\$|(?:com|lpt)[1-9¹²³]) *(?:\..*)?", re.IGNORECASE
)


def _safe_name(name: str) -> None:
    # Files in the new ZIP must be portable, flat names, never a path from the DAT.
    if (
        not name
        or name.endswith((" ", "."))
        or _WINDOWS_DEVICE.fullmatch(name)
        or re.search(r'[\x00-\x1f<>:"/\\|?*]', name)
        or len(name.encode("utf-8")) > 255
    ):
        raise ValueError(f"不安全的街机文件名 {name!r}")


def _link(path: Path) -> bool:
    metadata = path.lstat()
    return stat.S_ISLNK(metadata.st_mode) or bool(
        getattr(metadata, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    )


class _Chip(NamedTuple):
    name: str
    size: int
    crc: int
    sha1: str
    optional: bool

    @property
    def key(self) -> tuple[int, int]:
        return self.size, self.crc


class _Set(NamedTuple):
    name: str
    parent: str
    bios: bool
    runnable: bool
    chips: tuple[_Chip, ...]
    devices: tuple[str, ...]
    disk: bool
    samples: bool
    preliminary: bool


def _parse_set(game: ET.Element, fbneo: bool) -> _Set:
    variants = game.findall("biosset")
    default = next(
        (b.get("name") for b in variants if b.get("default") == "yes"),
        variants[0].get("name") if variants else "",
    )
    chips = []
    for item in game.findall("rom"):
        if item.get("status") == "nodump":
            continue
        name = item.get("name", "")
        size = item.get("size", "")
        crc = item.get("crc", "")
        # Some FBNeo DAT exports omit BRF_OPT on the unused PGM PAL.
        optional = (
            item.get("optional") == "yes"
            or bool(default and item.get("bios") and item.get("bios") != default)
            or (fbneo and (name, size, crc.lower()) == ("pal.u7", "279", "bfa23d78"))
        )
        chips.append(
            _Chip(
                name,
                int(size) if re.fullmatch("[0-9]{1,12}", size) else -1,
                int(crc, 16) if re.fullmatch("[0-9a-fA-F]{1,8}", crc) else -1,
                item.get("sha1", "").lower(),
                optional,
            )
        )
    return _Set(
        game.get("name", ""),
        (game.get("romof") or game.get("cloneof", "")).casefold(),
        game.get("isbios") == "yes",
        game.get("isdevice") != "yes" and game.get("runnable") != "no",
        tuple(chips),
        tuple(dict.fromkeys(d.get("name", "").casefold() for d in game.findall("device_ref"))),
        any(d.get("optional") != "yes" and d.get("status") != "nodump" for d in game.findall("disk")),
        game.find("sample") is not None or bool(game.get("sampleof")),
        game.find("driver[@status='preliminary']") is not None,
    )


def _load_dat(path: Path) -> tuple[dict[str, _Set], str | None]:
    if not path.is_file() or path.stat().st_size > 1024**3:
        raise ValueError("DAT 应为不超过 1 GiB 的 XML 文件")
    sets = {}
    family = None
    try:
        # Full MAME exports can be hundreds of MiB. Discard unrelated XML fields.
        with path.open("rb") as stream:
            for _, item in ET.iterparse(stream, events=("end",)):
                if item.tag == "header":
                    header = " ".join(
                        item.findtext(tag, "") for tag in ("name", "description", "author")
                    ).casefold()
                    if "finalburn neo" in header or "fbneo" in header:
                        family = "fbneo"
                    elif re.search(r"\bmame\b", header):
                        family = "mame"
                elif item.tag == "mame":
                    family = "mame"
                elif item.tag in ("game", "machine"):
                    game = _parse_set(item, family == "fbneo")
                    key = game.name.casefold()
                    if not key or key in sets:
                        raise ValueError(f"DAT 驱动缺少名称或重名 {game.name!r}")
                    sets[key] = game
                    item.clear()
    except (ET.ParseError, LookupError) as exc:
        raise ValueError(f"无法读取 XML DAT ({exc})") from exc
    if not sets:
        raise ValueError("DAT 中没有 game 或 machine，请使用 XML 格式")
    return sets, family


class _Member(NamedTuple):
    path: Path
    name: str
    size: int
    crc: int

    @property
    def key(self) -> tuple[int, int]:
        return self.size, self.crc


@dataclass(frozen=True)
class Recipe:
    name: str
    size: int
    notes: list[str]
    parts: tuple[tuple[_Chip, _Member], ...]


def _members(path: Path) -> list[_Member]:
    if _link(path) or not path.is_file() or path.stat().st_size > 4 * 1024**3:
        raise ValueError("跳过链接、非普通文件或大于 4 GiB 的 ZIP")
    result = []
    seen = set()
    expanded = 0
    try:
        with zipfile.ZipFile(path) as archive:
            if len(archive.filelist) > 16384:
                raise ValueError("ZIP 成员过多")
            for info in archive.infolist():
                if info.is_dir():
                    continue
                name = info.filename
                if (
                    info.flag_bits & 1
                    or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                    or stat.S_ISLNK(info.external_attr >> 16)
                ):
                    raise ValueError(f"不支持的压缩方式、加密文件或链接 {name!r}")
                if info.orig_filename != name or name.casefold() in seen:
                    raise ValueError(f"重复或异常 ZIP 成员 {name!r}")
                for component in name.split("/"):
                    _safe_name(component)
                seen.add(name.casefold())
                expanded += info.file_size
                if info.file_size > _CHIP_LIMIT or expanded > 8 * 1024**3:
                    raise ValueError("ZIP 展开尺寸超过上限")
                result.append(_Member(path, name, info.file_size, info.CRC))
    except _ZIP_ERRORS as exc:
        raise ValueError(f"ZIP 无法读取 ({exc})") from exc
    return result


class Arcade:
    """Index local ZIP headers once. Verify the actual chip data while writing."""

    def __init__(self, dat: Path, roots: list[Path]):
        self._sets, self.family = _load_dat(Path(dat))
        self._pool: dict[tuple[int, int], list[_Member]] = defaultdict(list)
        self._files: dict[Path, list[_Member]] = {}
        self.warnings: list[str] = []
        for directory in dict.fromkeys(Path(p).absolute() for p in roots):
            if not directory.is_dir() or _link(directory):
                raise ValueError(f"街机依赖目录不存在或为链接 {directory}")
            for current, children, names in os.walk(directory, onerror=self._warn):
                folder = Path(current)
                children[:] = sorted(d for d in children if not _link(folder / d))
                for name in sorted(names):
                    if name.lower().endswith(".zip"):
                        try:
                            self._index(folder / name)
                        except (OSError, ValueError) as exc:
                            self.warnings.append(f"未索引 {name} ({exc})")

    def _warn(self, exc: OSError) -> None:
        self.warnings.append(f"未读取依赖目录 ({exc})")

    def _index(self, path: Path) -> list[_Member]:
        if path not in self._files:
            entries = _members(path)
            self._files[path] = entries
            for entry in entries:
                self._pool[entry.key].append(entry)
        return self._files[path]

    def _requirements(self, game: _Set, notes: list[str]) -> list[_Chip]:
        chips: dict[str, _Chip] = {}
        seen = set()
        queue = [game]
        # In FBNeo and MAME exports each clone already lists the parent chips
        # it actually uses. Including ALL parent chips can overwrite its program.
        while queue:
            current = queue.pop()
            if current.name in seen:
                continue
            seen.add(current.name)
            if current.disk:
                raise ValueError(f"{current.name} 依赖 CHD，不能只靠 ZIP 重建")
            if current.samples:
                notes.append(f"{current.name} 另需采样音频，请单独核对")
            for chip in current.chips:
                if chip.optional and chip.crc < 0:
                    continue
                _safe_name(chip.name)
                if (
                    chip.crc < 0
                    or not 0 < chip.size <= _CHIP_LIMIT
                    or (chip.sha1 and not re.fullmatch("[0-9a-f]{40}", chip.sha1))
                ):
                    raise ValueError(f"芯片缺少可验证的 CRC、长度或 SHA-1，或尺寸超限 {chip.name}")
                key = chip.name.casefold()
                other = chips.get(key)
                if other:
                    if other.key != chip.key or (other.sha1 and chip.sha1 and other.sha1 != chip.sha1):
                        raise ValueError(f"DAT 存在同名不同内容芯片 {chip.name}")
                    chip = other._replace(
                        sha1=other.sha1 or chip.sha1, optional=other.optional and chip.optional
                    )
                chips[key] = chip
            for name in current.devices:
                if name not in self._sets:
                    raise ValueError(f"DAT 缺少设备定义 {name}")
                queue.append(self._sets[name])
            chain = {current.name.casefold()}
            parent = current.parent
            while parent:
                if parent in chain or parent not in self._sets:
                    raise ValueError(f"DAT 父集缺失或循环引用 {parent}")
                chain.add(parent)
                ancestor = self._sets[parent]
                if ancestor.bios:
                    queue.append(ancestor)
                parent = ancestor.parent
        return list(chips.values())

    def plan(self, source: Path) -> Recipe:
        source = Path(source).absolute()
        key = source.stem.casefold()
        if source.suffix.lower() != ".zip":
            raise ValueError("街机自动补件仅支持 ZIP")
        game = self._sets.get(key)
        if game is None or game.bios or not game.runnable:
            raise ValueError(f"DAT 未找到可运行的同名驱动 {source.stem}，请核对核心版本")
        _safe_name(game.name)
        _safe_name(game.name + ".zip")
        notes = []
        if game.preliminary:
            notes.append("驱动标记为 preliminary，可能无法运行")
        required = self._requirements(game, notes)
        entries = self._index(source)
        # Only select this revision in a merged ZIP. Do not silently replace
        # modified program data with a matching chip from a different archive.
        local = [m for m in entries if "/" not in m.name or m.name.split("/", 1)[0].casefold() == key]
        expected = {c.key for c in required}
        for member in local:
            if member.key not in expected and not member.name.lower().endswith((".txt", ".nfo")):
                raise ValueError(f"源芯片 {member.name} 与 DAT 不符，疑似改版或版本不匹配，已跳过")
        if len(entries) != len(local):
            notes.append("仅提取当前驱动，合并包的其他子目录不随包复制")
        owned = {m.key: m for m in local}
        if not any(c.key in owned for c in required if not c.optional):
            raise ValueError("源 ZIP 未匹配到本驱动的必需芯片")
        parts = []
        missing = []
        added = 0
        for chip in required:
            donor = owned.get(chip.key)
            if donor is None:
                if chip.optional:
                    continue
                candidates = self._pool.get(chip.key)
                if not candidates:
                    missing.append(f"{chip.name} ({chip.size} B, CRC {chip.crc:08x})")
                    continue
                donor = candidates[0]
                added += 1
            parts.append((chip, donor))
        if missing:
            raise ValueError(f"缺少 {len(missing)} 个必需芯片，" + "、".join(missing[:8]))
        # Estimate space conservatively, including ZIP headers and deflate overhead.
        raw = sum(c.size for c, _ in parts)
        if raw > _SET_LIMIT or len(parts) > 4096:
            raise ValueError("重建包展开尺寸或芯片数量超过上限")
        estimate = raw + raw // 100 + 1024 * (len(parts) + 1)
        notes.append(f"街机独立 ZIP 共 {len(parts)} 个芯片，从本地补入 {added} 个")
        return Recipe(game.name + ".zip", estimate, notes, tuple(parts))

    @staticmethod
    def build(recipe: Recipe, out: BinaryIO) -> None:
        """Write a reproducible ZIP. On failure the caller discards the staged file."""
        try:
            with ExitStack() as stack:
                target = stack.enter_context(zipfile.ZipFile(out, "w"))
                donors = {}
                for chip, member in recipe.parts:
                    if member.path not in donors:
                        if _link(member.path) or not member.path.is_file():
                            raise ValueError(f"依赖文件发生变化 {member.path.name}")
                        donors[member.path] = stack.enter_context(zipfile.ZipFile(member.path))
                    archive = donors[member.path]
                    source_info = archive.getinfo(member.name)
                    if (source_info.file_size, source_info.CRC) != chip.key:
                        raise ValueError(f"依赖芯片扫描后发生变化 {member.name}")
                    meta = zipfile.ZipInfo(chip.name)
                    meta.compress_type = zipfile.ZIP_DEFLATED
                    meta.create_system = 3
                    meta.external_attr = 0o100644 << 16
                    sha1 = hashlib.sha1(usedforsecurity=False) if chip.sha1 else None
                    size = crc = 0
                    with archive.open(source_info) as src, target.open(meta, "w") as dst:
                        while data := src.read(1024 * 1024):
                            size += len(data)
                            crc = zlib.crc32(data, crc)
                            if sha1:
                                sha1.update(data)
                            dst.write(data)
                    if (size, crc) != chip.key or (sha1 and sha1.hexdigest() != chip.sha1):
                        raise ValueError(f"芯片数据校验失败 {chip.name}")
        except _ZIP_ERRORS + (KeyError,) as exc:
            raise ValueError(f"街机 ZIP 重建失败 ({exc})") from exc
