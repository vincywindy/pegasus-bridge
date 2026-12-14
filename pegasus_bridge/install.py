"""Write one game at a time. Stage, verify, then publish. Never replace a ROM."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import tempfile
import zipfile
import zlib
from contextlib import ExitStack, contextmanager
from pathlib import Path
from xml.etree import ElementTree as ET

from .arcade import Arcade
from .catalog import inside
from .plan import Item, Part, digest

ERRORS = (OSError, ValueError, RuntimeError, EOFError, zipfile.BadZipFile, zlib.error, ET.ParseError)


@contextmanager
def exclusive_lock(library):
    path = library / ".pegasus-bridge.lock"
    try:
        lock = path.open("x", encoding="utf-8")
    except FileExistsError:
        raise ValueError(f"库已锁定，确认没有迁移进程后再移走 {path}") from None
    try:
        with lock:
            lock.write(f"pid={os.getpid()}\n")
        yield
    finally:
        path.unlink(missing_ok=True)


def stage(part: Part, dest: Path | None, args, *, scratch=None):
    """For an existing game, hash the source stream without staging a second copy."""
    inside(args.source, part.source)
    if part.fingerprint() != part.stamp:
        raise ValueError(f"计划生成后文件被改动 {part.source.name}")
    with ExitStack() as stack:
        out = None
        if dest is not None:
            dest.parent.mkdir(exist_ok=True, parents=True)
            out = stack.enter_context(dest.open("xb"))
        if part.recipe:
            buffer = out or stack.enter_context(
                tempfile.SpooledTemporaryFile(max_size=8 * 1024**2, dir=scratch)
            )
            Arcade.build(part.recipe, buffer)
            buffer.flush()
            if dest:
                os.fsync(buffer.fileno())
                with zipfile.ZipFile(dest) as archive:
                    if archive.testzip():
                        raise ValueError("街机 ZIP 回读 CRC 失败")
                part.digest = digest(dest)
            else:
                buffer.seek(0)
                part.digest = hashlib.file_digest(buffer, "sha256").hexdigest()
        else:
            if part.member:
                z = stack.enter_context(zipfile.ZipFile(part.source))
                src = stack.enter_context(z.open(part.member))
            else:
                src = stack.enter_context(part.source.open("rb"))
            sha = hashlib.sha256()
            copied = 0
            while data := src.read(2 * 1024**2):
                sha.update(data)
                copied += len(data)
                if out:
                    out.write(data)
            if copied != part.size or (part.digest and sha.hexdigest() != part.digest):
                raise ValueError(f"源文件大小或校验值已变 {part.source.name}")
            part.digest = sha.hexdigest()
            if out:
                out.flush()
                os.fsync(out.fileno())
    if part.fingerprint() != part.stamp or (dest and digest(dest) != part.digest):
        raise ValueError(f"文件校验失败 {part.source.name}")


def publish(src: Path, target: Path):
    """No replace. On shares without hard links fall back to an exclusive copy."""
    if os.name == "nt" or src.is_dir():
        if os.path.lexists(target):
            raise FileExistsError(target)
        os.rename(src, target)
        return
    try:
        os.link(src, target)
    except FileExistsError:
        raise
    except OSError:
        with target.open("xb") as dest:
            try:
                with src.open("rb") as f:
                    shutil.copyfileobj(f, dest, 2 * 1024**2)
                dest.flush()
                os.fsync(dest.fileno())
                if digest(target) != digest(src):
                    raise ValueError("目标共享目录回读不一致")
            except BaseException:
                dest.close()
                target.unlink(missing_ok=True)
                raise


def transfer(row: Item, args, base: Path, temp: Path):
    dest = base / row.name
    inside(args.library, dest)
    have = dest.exists()
    stage_path = temp / "game"
    for part in row.parts:
        if have:
            path = base / row.path(part)
            inside(args.library, path)
            stage(part, None, args, scratch=temp)
            if not path.is_file() or digest(path) != part.digest:
                raise ValueError(f"已存在且 SHA-256 不同，未覆盖 {path.name}")
        else:
            stage(part, stage_path / part.name if row.folder else stage_path, args)
    if not have:
        inside(args.library, dest)
        publish(stage_path, dest)
    row.status = "same" if have else "done"
    if row.art:
        try:
            path = base / row.art.name
            inside(args.library, path)
            if path.exists():
                if not path.is_file() or digest(path) != row.art.digest:
                    raise ValueError("已有封面内容不同")
            else:
                path.parent.mkdir(exist_ok=True)
                stage(row.art, temp / "cover", args)
                publish(temp / "cover", path)
        except ERRORS as exc:
            row.notes.append(f"封面未写入，{exc}")
            row.art = None


def gamelist(library, platform):
    path = library / "roms" / platform / "gamelist.xml"
    inside(library, path)
    if not path.exists():
        return path, None, ET.Element("gameList")
    if path.stat().st_size > 64 * 1024**2:
        raise ValueError("已有 gamelist.xml 超过 64 MiB")
    original = path.read_bytes()
    if b"<!DOCTYPE" in original.upper() or b"\0" in original:
        raise ValueError("不合并含 DTD 或非 UTF-8 的 gamelist.xml")
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True, insert_pis=True))
    root = ET.fromstring(original.decode("utf-8-sig"), parser=parser)
    if root.tag != "gameList":
        raise ValueError("已有 gamelist.xml 根节点不是 gameList")
    return path, original, root


def append_metadata(library, platform, rows):
    path, original, root = gamelist(library, platform)
    existing = {
        e.findtext("path", "").replace("\\", "/").removeprefix("./").casefold()
        for e in root
        if e.tag in ("game", "folder")
    }
    changed = False
    for row in rows:
        if row.name.casefold() in existing:
            continue
        el = ET.SubElement(root, "game")
        fields = row.game.fields
        values = {
            "path": "./" + row.name,
            "name": row.game.title,
            "desc": "\n".join(fields.get("description", [])).replace("\\n", "\n"),
            "genre": ", ".join(fields.get("genre", [])),
            "publisher": ", ".join(fields.get("publisher", [])),
            "cover": "./" + row.art.name.as_posix() if row.art else "",
        }
        for tag, value in values.items():
            if value:
                ET.SubElement(el, tag).text = re.sub(
                    r"[\x00-\x08\x0b-\x0c\x0e-\x1f\ufffe\uffff]", "", value
                )
        changed = True
    if not changed:
        return
    if not original:
        ET.indent(root)
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    ET.fromstring(data)
    with tempfile.TemporaryDirectory(prefix=".bridge-", dir=path.parent) as tmp:
        staged = Path(tmp) / "new.xml"
        with staged.open("xb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        if staged.read_bytes() != data:
            raise ValueError("XML 写后复核失败")
        if original is not None:
            backup = (
                library / ".pegasus-backups" / platform / (hashlib.sha256(original).hexdigest() + ".xml")
            )
            inside(library, backup)
            backup.parent.mkdir(parents=True, exist_ok=True)
            if not backup.exists():
                with backup.open("xb") as out:
                    out.write(original)
            if backup.read_bytes() != original or path.read_bytes() != original:
                raise ValueError("备份校验失败或扫描期间 XML 发生变化")
            os.replace(staged, path)
        else:
            publish(staged, path)


def execute(rows, args, issues, progress):
    library = args.library
    pending = [r for r in rows if r.status in ("ready", "check")]
    if not pending:
        return
    library.mkdir(parents=True, exist_ok=True)
    by_platform = {}
    with exclusive_lock(library):
        for i, row in enumerate(pending, 1):
            progress(i, len(pending), row.game.title)
            base = library / row.kind / row.platform
            try:
                inside(library, base)
                base.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory(prefix=".bridge-", dir=base) as tmp:
                    transfer(row, args, base, Path(tmp))
                if row.kind == "roms":
                    by_platform.setdefault(row.platform, []).append(row)
            except ERRORS as exc:
                row.notes.append(str(exc))
                row.status = "error"
        if not args.no_metadata:
            for platform, games in by_platform.items():
                try:
                    append_metadata(library, platform, games)
                except ERRORS as exc:
                    issues.append(f"{platform} 元数据未合并，保留原文件：{exc}")
