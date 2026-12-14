"""Build a read-only, per-game migration plan. A bad game never triggers a filename guess."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from .arcade import Arcade, Recipe
from .catalog import (
    ARCADE,
    CARTRIDGES,
    EXT,
    Game,
    canonical,
    cover,
    discover,
    inside,
    local,
    parse,
    read_text,
    safe_name,
)


@dataclass
class Part:
    source: Path
    name: Path
    size: int
    member: str | None = None
    recipe: Recipe | None = None
    digest: str = ""
    stamp: tuple = field(init=False)

    def __post_init__(self):
        self.stamp = self.fingerprint()

    def fingerprint(self):
        st = self.source.stat()
        return st.st_size, st.st_mtime_ns


@dataclass
class Item:
    platform: str
    game: Game
    status: str = "ready"
    name: str = ""
    folder: bool = False
    parts: list[Part] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    art: Part | None = None
    need: int = 0
    kind: str = "roms"

    def path(self, part: Part) -> Path:
        return Path(self.name) / part.name if self.folder else Path(self.name)

    @property
    def size(self) -> int:
        return sum(p.size for p in self.parts) + (self.art.size if self.art else 0)


def digest(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def media_sequence(game: Game, platform: str) -> list[Path]:
    """Include tracks referred to by CUE/M3U without ever rewriting the playlist."""
    base = game.config.parent
    paths, active = {}, set()

    def visit(p, level=0, track=False):
        if p in active or level > 3:
            raise ValueError(f"列表循环或嵌套过深 {p.name}")
        ext = p.suffix.lower()[1:]
        allowed = EXT[platform].split()
        if platform in CARTRIDGES:
            allowed += ["zip"]
        if track:
            allowed = ["bin", "wav", "flac", "ogg", "iso", "img"]
        if ext not in allowed or (ext == "bin" and platform not in CARTRIDGES and not track):
            raise ValueError(f"不支持的文件或缺少 CUE 引用 {p.name}")
        if p in paths:
            return
        paths[p] = None
        if ext not in ("cue", "m3u"):
            return
        active.add(p)
        lines = read_text(p, 2 * 1024**2).splitlines()
        refs = []
        for raw in lines:
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            if ext == "cue":
                if not re.match(r"^FILE\b", s, re.IGNORECASE):
                    continue
                m = re.fullmatch(r'FILE\s+(?:"([^"]+)"|(\S+))\s+\S+', s, re.IGNORECASE)
                if not m:
                    raise ValueError(f"CUE 文件行无效 {s}")
                s = m[1] or m[2]
            if "\\" in s:
                raise ValueError(f"播放列表含不可移植的反斜杠 {s}，未修改")
            refs.append(local(p.parent, s))
        if not refs:
            raise ValueError(f"空列表 {p.name}")
        for ref in refs:
            visit(ref, level + 1, ext == "cue")
        active.remove(p)

    declared = [local(base, ref) for ref in game.files]
    if len(set(declared)) != len(declared):
        raise ValueError("file/files 中有重复引用")
    for p in sorted(declared, key=lambda f: f.suffix.lower() not in {".m3u", ".cue"}):
        if p not in paths:
            visit(p)
    return list(paths)


def cartridge(p: Path, platform: str) -> Part:
    with zipfile.ZipFile(p) as z:
        entries = [
            i
            for i in z.infolist()
            if not i.is_dir() and Path(i.filename).suffix.lower()[1:] in CARTRIDGES[platform].split()
        ]
        if len(entries) != 1:
            raise ValueError(f"{p.name} 含 {len(entries)} 个候选卡带，不能唯一确定")
        info = entries[0]
        if not 0 < info.file_size <= 1024**3 or info.flag_bits & 1:
            raise ValueError(f"空、加密或超出 1 GiB 的卡带 {p.name}")
        # Never use a ZIP member path as a destination.
        return Part(p, p.with_suffix(Path(info.filename).suffix.lower()), info.file_size, info.filename)


def plan_game(row: Item, arcade: Arcade | None, args):
    game, platform = row.game, row.platform
    if game.errors:
        raise ValueError("；".join(game.errors))
    if not game.title or not game.files or any(not ref for ref in game.files):
        raise ValueError("缺少 game 或 file/files")
    paths = media_sequence(game, platform)
    common = Path(os.path.commonpath([str(p.parent) for p in paths]))
    is_arcade = platform in ARCADE
    for p in paths:
        if is_arcade and arcade:
            recipe = arcade.plan(p)
            row.notes.extend(recipe.notes)
            part = Part(p, p.with_name(recipe.name), recipe.size, recipe=recipe)
        elif is_arcade and not args.arcade_copy:
            raise ValueError("街机需指定同核心 --dat，或明确使用 --arcade-copy 原样复制")
        elif platform in CARTRIDGES and p.suffix.lower() == ".zip":
            part = cartridge(p, platform)
        else:
            if is_arcade:
                row.notes.append("街机原样复制，未检查依赖")
            part = Part(p, p, p.stat().st_size)
        part.name = part.name.relative_to(common)
        row.parts.append(part)
    if args.cheats:
        for p in paths:
            for ext in [".cht", ".ini"] if platform == "fbneo" else [".cht"]:
                candidate = p.with_suffix(ext)
                if candidate.is_file():
                    side = local(p.parent, candidate.name)
                    row.parts.append(Part(side, Path("cheat") / side.name, side.stat().st_size))
                    break
    names = [part.name.as_posix().casefold() for part in row.parts]
    if len(set(names)) != len(names):
        raise ValueError("同一游戏内的文件名冲突")
    if not args.no_metadata:
        try:
            img = cover(game, row.notes)
            if img:
                if img.stat().st_size > 32 * 1024**2:
                    raise ValueError("封面超过 32 MiB")
                sha = digest(img)
                row.art = Part(
                    img, Path("covers") / (sha + img.suffix.lower()), img.stat().st_size, digest=sha
                )
        except (ValueError, OSError) as exc:
            row.notes.append(f"封面已跳过，{exc}")
    row.folder = is_arcade or len(row.parts) > 1
    label = safe_name(game.title)
    if is_arcade:
        label = safe_name(f"{label[:43]} [{row.parts[0].name.stem}]")
    row.name = label if row.folder else label + row.parts[0].name.suffix.lower()
    if row.name.casefold() in {"gamelist.xml", "covers", "media", "images", "videos", "manuals"}:
        row.name += " [Game]"


def target_check(row: Item, library: Path):
    base = library / row.kind / row.platform
    dest = base / row.name
    inside(library, dest)
    row.need = sum(p.size for p in row.parts)
    if dest.exists():
        if row.folder != dest.is_dir():
            raise ValueError("目标文件与目录类型冲突")
        for part in row.parts:
            target = base / row.path(part)
            inside(library, target)
            if not target.is_file() or (not part.recipe and target.stat().st_size != part.size):
                raise ValueError(f"目标已存在且不完整或大小不同，保留原件 {row.name}")
        row.status, row.need = "check", 0
    if row.art:
        target = base / row.art.name
        inside(library, target)
        if not target.exists():
            row.need += row.art.size


def scan(args, issues):
    rows, roots, used = [], set(), {}
    for config in discover(args.source, issues.append):

        def warn(message, config=config):
            issues.append(f"{config.relative_to(args.source)} · {message}")

        try:
            for game in parse(config, warn):
                folder = config.parent.name
                platform = (
                    args.mapping.get(folder.casefold())
                    or canonical(folder)
                    or canonical(game.collection)
                )
                if args.platform and platform not in args.platform:
                    continue
                if platform in ARCADE:
                    roots.add(config.parent)
                if args.title and game.title.casefold() not in args.title:
                    continue
                row = Item(platform, game)
                if not platform:
                    row.status = "skip"
                    row.notes.append(f"未识别平台 {folder}，请用 --map 明确指定")
                rows.append(row)
        except (OSError, ValueError) as exc:
            warn(str(exc))
    arcade = None
    if roots and args.dat:
        if len({row.platform for row in rows if row.platform in ARCADE}) > 1:
            raise ValueError(
                "一次 DAT 只适配一个平台，请用 --platform fbneo 或 --platform mame 分开运行"
            )
        for rel in ["RetroArch/system", "retroarch/system", "bios", "BIOS", "system"]:
            path = args.source / rel
            if path.is_dir():
                inside(args.source, path)
                roots.add(path)
        arcade = Arcade(args.dat, sorted(roots.union(args.donor)))
        if arcade.family and any(
            r.platform in {"fbneo", "mame"} and r.platform != arcade.family for r in rows
        ):
            raise ValueError(f"DAT 标识为 {arcade.family}，与指定街机平台不一致")
        issues.extend(arcade.warnings)
    for row in rows:
        if not row.platform:
            continue
        try:
            plan_game(row, arcade, args)
            key = (row.platform, row.name.casefold())
            if key in used:
                suffix = hashlib.sha256(
                    (row.game.config.relative_to(args.source).as_posix() + str(row.game.files)).encode()
                ).hexdigest()[:10]
                stem, ext = (row.name, "") if row.folder else os.path.splitext(row.name)
                row.name = f"{stem} [{suffix}]{ext}"
                row.notes.append("同名游戏，已用来源标识区分")
                key = (row.platform, row.name.casefold())
                if key in used:
                    raise ValueError("配置重复，未重复导入")
            used[key] = row
            target_check(row, args.library)
        except (ValueError, OSError, zipfile.BadZipFile, RuntimeError) as e:
            row.status, row.need = "skip", 0
            row.notes.append(str(e))
    if not rows:
        issues.append("没有找到符合条件的游戏，检查源目录、平台过滤和 metadata.pegasus.txt")
    for slug, ref in args.firmware:
        game = Game(args.source, 0, ref, slug, {"files": [ref]})
        row = Item(slug, game, kind="bios")
        try:
            p = local(args.source, ref)
            if p.suffix.lower() not in {".bin", ".bios", ".rom", ".zip", ".img", ".fd", ".nds", ".dat"}:
                raise ValueError("不支持的固件类型")
            row.name = p.name
            if (slug, p.name.casefold()) in used and used[(slug, p.name.casefold())].kind == "bios":
                raise ValueError("固件目标重名")
            used[(slug, p.name.casefold())] = row
            row.parts.append(Part(p, Path(p.name), p.stat().st_size))
            target_check(row, args.library)
        except (ValueError, OSError) as exc:
            row.status, row.need = "skip", 0
            row.notes.append(str(exc))
        rows.append(row)
    return rows


def space(library: Path):
    ancestor = library
    while not ancestor.exists():
        ancestor = ancestor.parent
    return shutil.disk_usage(ancestor).free
