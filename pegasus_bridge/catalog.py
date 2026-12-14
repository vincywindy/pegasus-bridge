"""Read Pegasus metadata as data. No launch commands or glob expressions are evaluated."""

from __future__ import annotations

import os
import re
import stat
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath

# Canonical RomM 5.5 platform slugs, and supported standalone containers.
CARTRIDGES = {
    "nes": "nes fds unf unif",
    "snes": "smc sfc fig swc",
    "gb": "gb",
    "gbc": "gbc gb",
    "gba": "gba agb",
    "genesis": "md gen smd bin",
    "nds": "nds",
    "n64": "n64 z64 v64",
    "sega32": "32x bin",
    "gamegear": "gg",
    "sms": "sms",
    "tg16": "pce",
    "lynx": "lnx",
    "virtualboy": "vb",
    "neo-geo-pocket": "ngp",
    "neo-geo-pocket-color": "ngc ngpc ngp",
    "wonderswan": "ws",
    "wonderswan-color": "wsc ws",
    "atari2600": "a26 bin",
    "atari5200": "a52 bin",
    "atari7800": "a78 bin",
}
ARCADE = {"mame", "fbneo", "arcade"}
EXT = {
    **CARTRIDGES,
    **dict.fromkeys(ARCADE, "zip"),
    "psx": "chd iso pbp cue m3u bin",
    "ps2": "chd iso cso gz m3u",
    "psp": "iso cso chd pbp",
    "3ds": "3ds cci cxi 3dsx",
    "ngc": "gcm iso gcz rvz ciso",
    "wii": "iso wbfs rvz gcz wad",
    "dc": "chd cdi m3u",
    "saturn": "iso chd cue m3u bin",
    **dict.fromkeys(("3do", "segacd", "neo-geo-cd", "turbografx-cd", "pc-fx"), "chd cue m3u bin iso"),
}
ALIASES = {
    "fc": "nes",
    "famicom": "nes",
    "sfc": "snes",
    "super famicom": "snes",
    "md": "genesis",
    "megadrive": "genesis",
    "md-cd": "segacd",
    "md-32x": "sega32",
    "ps1": "psx",
    "ps": "psx",
    "playstation": "psx",
    "gc": "ngc",
    "gamecube": "ngc",
    "ss": "saturn",
    "dreamcast": "dc",
    "wii ware": "wii",
    "game boy": "gb",
    "game boy color": "gbc",
    "game boy advance": "gba",
    "nintendo ds": "nds",
    "nintendo 64": "n64",
    "nintendo 3ds": "3ds",
    "n3ds": "3ds",
    "light gun": "mame",
    "gg": "gamegear",
    "pce": "tg16",
    "pce-cd": "turbografx-cd",
    "virtual boy": "virtualboy",
    "neogeo-cd": "neo-geo-cd",
    "ngpc": "neo-geo-pocket-color",
    "ws": "wonderswan",
    "wsc": "wonderswan-color",
    "fba": "fbneo",
    "红白机": "nes",
    "超级任天堂": "snes",
    "街机": "arcade",
}
BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
METADATA = re.compile(r"(?:.*\.)?metadata(?:\.pegasus)?\.txt$", re.IGNORECASE)
SKIP = {
    "media",
    ".git",
    "node_modules",
    "fix",
    "@eadir",
    "__macosx",
    "emulators",
    "retroarch",
    "$recycle.bin",
    "system volume information",
}
IMAGE = {".png", ".jpeg", ".jpg", ".webp"}


def canonical(value: str) -> str:
    name = value.strip().casefold()
    name = re.sub(r"\s+(?:hack(?:\(.*\))?|plus|汉化|改版)$", "", name)
    if name.split(" ")[0] in ("mame", "fbneo"):
        return name.split(" ")[0]
    return ALIASES.get(name, name if name in EXT else "")


def safe_name(title: str) -> str:
    name = BAD.sub("_", unicodedata.normalize("NFC", title)).strip(" .")[:64].rstrip(" .")
    if not name:
        raise ValueError("无有效文件名")
    return "_" + name if reserved(name) else name


def reserved(value: str) -> bool:
    return bool(
        re.match(
            r"^(?:con|prn|aux|nul|conin\$|conout\$|(?:com|lpt)[1-9¹²³]) *(?:\.|$)", value, re.IGNORECASE
        )
    )


def link(p: Path) -> bool:
    st = p.lstat()
    return stat.S_ISLNK(st.st_mode) or bool(
        getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def inside(root: Path, p: Path) -> None:
    """Reject symlinks, Windows junctions and escapes, including dangling links."""
    if not p.is_relative_to(root) or ".." in p.parts:
        raise ValueError(f"路径越界 {p}")
    part = root
    for name in p.relative_to(root).parts:
        part /= name
        try:
            if link(part):
                raise ValueError(f"不跟随链接或重解析点 {part}")
        except FileNotFoundError:
            break


def local(root: Path, ref: str) -> Path:
    if not ref or PureWindowsPath(ref).anchor or ":" in ref:
        raise ValueError(f"仅支持相对路径 {ref!r}")
    path = Path(ref.replace("\\", "/"))
    if not path.parts or any(
        x == ".." or BAD.search(x) or reserved(x) or x.endswith((" ", ".")) for x in path.parts
    ):
        raise ValueError(f"不安全的文件路径 {ref!r}")
    p = root / path
    inside(root, p)
    if not p.is_file() or not p.stat().st_size:
        raise ValueError(f"文件缺失、为空或不可读 {ref}")
    return p


def read_text(path: Path, maximum=32 * 1024**2) -> str:
    if path.stat().st_size > maximum:
        raise ValueError("配置或列表文件过大")
    b = path.read_bytes()
    if b"\0" in b:
        raise ValueError("配置包含 NUL，需 UTF-8 或 GB18030")
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("gb18030")


@dataclass
class Game:
    config: Path
    line: int
    title: str
    collection: str
    fields: dict[str, list[str]] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    @property
    def files(self):
        return self.fields.get("files", [])


def discover(source: Path, warn):
    """Prefer the Pegasus G Roms tree if present. Avoid traversing media and emulators."""
    roms = next((p for p in source.iterdir() if p.name.casefold() == "roms" and p.is_dir()), source)
    inside(source, roms)
    for base, dirs, names in os.walk(roms, onerror=lambda e: warn(str(e))):
        root = Path(base)
        kept = []
        for d in sorted(dirs):
            if d.casefold() in SKIP or d.startswith("."):
                continue
            try:
                if not link(root / d):
                    kept.append(d)
            except OSError as e:
                warn(str(e))
        dirs[:] = kept
        candidates = sorted(n for n in names if METADATA.fullmatch(n))
        has_main = any(n.casefold() == "metadata.pegasus.txt" for n in candidates)
        for n in candidates:
            if has_main and n.casefold() == "metadata.txt":
                continue
            f = root / n
            try:
                inside(source, f)
                yield f
            except (ValueError, OSError) as e:
                warn(str(e))


def parse(path: Path, warn):
    game, collection, key = None, "", ""
    for line, raw in enumerate(read_text(path).splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if raw[0].isspace() and key:
            if game and key != "game":
                game.fields[key].append("" if s == "." else s)
            continue
        match = re.match(r"^([\w.-]+)\s*:\s*(.*)$", s)
        if not match:
            message = f"第 {line} 行无法解析"
            if game:
                game.errors.append(message)
            else:
                warn(message)
            key = ""
            continue
        key, value = match[1].casefold().replace("-", "_"), match[2].strip()
        if key in ("collection", "game"):
            if game:
                yield game
            if key == "game":
                game = Game(path, line, value, collection)
            else:
                game, collection = None, value
                if not value:
                    warn(f"第 {line} 行的 collection 为空")
        elif game:
            if key == "file":
                key = "files"
            field_values = game.fields.setdefault(key, [])
            if value:
                field_values.append(value)
        elif key in ("file", "files") and not collection:
            warn(f"第 {line} 行的文件没有关联游戏")
    if game:
        yield game
    else:
        warn("未找到显式 game 条目，不猜测目录中的游戏")


def cover(game: Game, notes: list[str]) -> Path | None:
    base = game.config.parent
    for value in game.fields.get("assets.box_front", []):
        try:
            p = local(base, value)
            if p.suffix.lower() not in IMAGE:
                raise ValueError("不支持的封面类型")
            return p
        except (OSError, ValueError) as e:
            notes.append(f"封面配置有误，忽略封面：{e}")
            return None
    parents = {Path(ref.replace("\\", "/")).parent for ref in game.files}
    refs = [*game.files, game.title]
    if len(parents) == 1 and Path(".") not in parents:
        refs.append(next(iter(parents)).as_posix())
    for ref in refs:
        stem = Path(ref.replace("\\", "/"))
        for key in dict.fromkeys([stem.stem, str(stem.with_suffix("")) if stem.name else "", ref]):
            if not key or ".." in key or ":" in key or key.startswith(("/", "\\")):
                continue
            folder = base / "media" / key.replace("\\", "/")
            inside(base, folder)
            if folder.is_dir():
                for f in sorted(folder.iterdir()):
                    if f.stem.casefold() in {"boxfront", "box_front"} and f.suffix.lower() in IMAGE:
                        return local(base, str(f.relative_to(base)))
    return None
