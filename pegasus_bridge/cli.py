"""Command-line and interactive entry points."""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

from . import __version__
from .catalog import EXT, canonical
from .install import ERRORS, execute, gamelist
from .plan import scan, space
from .report import STATES, amount, save, summary


def parser():
    p = argparse.ArgumentParser(
        prog="pegasus-bridge", description="只读扫描天马 G，复制到 RomM 结构 A。"
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("mode", choices=["plan", "apply"], help="plan 仅生成报告，apply 重新扫描并复制")
    p.add_argument(
        "--source", type=Path, default=os.getenv("BRIDGE_SOURCE"), help="天马根目录或 Roms 目录"
    )
    p.add_argument("--library", type=Path, default=os.getenv("BRIDGE_LIBRARY"), help="RomM library 目录")
    p.add_argument("--platform", action="append", default=[], help="平台，例如 gba,nes，可多次指定")
    p.add_argument("--title", action="append", default=[], help="按天马 game 标题精确筛选，可多次指定")
    p.add_argument(
        "--bios",
        action="append",
        default=[],
        metavar="SLUG=FILE",
        help="复制指定的自备固件，路径相对天马根目录",
    )
    p.add_argument(
        "--map", action="append", default=[], metavar="FOLDER=SLUG", help="指定来源目录名对应的平台"
    )
    g = p.add_mutually_exclusive_group()
    g.add_argument("--dat", type=Path, help="与所选街机核心匹配的 XML DAT")
    g.add_argument("--arcade-copy", action="store_true", help="原样复制街机 ZIP，跳过依赖检查")
    p.add_argument(
        "--donor", action="append", default=[], type=Path, help="额外街机 ZIP 目录，可多次指定"
    )
    p.add_argument("--cheats", action="store_true", help="带上同目录同名 .cht 或 FBNeo .ini")
    p.add_argument("--no-metadata", action="store_true", help="不复制封面，不写 gamelist.xml")
    p.add_argument("--report", type=Path, help="另存为新的 .html 或 .json 报告")
    return p


def platform(raw):
    value = canonical(raw)
    if not value:
        raise ValueError(f"未知平台 {raw}。支持 {', '.join(sorted(EXT))}")
    return value


def validate(args):
    if not args.source or not args.library:
        raise ValueError("请指定 --source 和 --library")
    args.source = args.source.resolve(strict=True)
    args.library = args.library.resolve()
    if not args.source.is_dir() or (args.library.exists() and not args.library.is_dir()):
        raise ValueError("来源和目标必须是目录")
    if args.library == args.library.parent or args.library.name.casefold() == "roms":
        raise ValueError("--library 应当是 roms 的父目录，且不是磁盘根目录")
    if (
        args.source.is_relative_to(args.library)
        or args.library.is_relative_to(args.source)
        or (args.library.exists() and args.source.samefile(args.library))
    ):
        raise ValueError("天马来源和 RomM 目录不可重叠")
    args.platform = {platform(s) for raw in args.platform for s in raw.split(",")}
    args.title = {s.casefold() for s in args.title}
    args.firmware = []
    for pair in args.bios:
        slug, sep, filename = pair.partition("=")
        if not sep or not filename:
            raise ValueError("--bios 应为 平台=来源相对路径")
        if args.platform and platform(slug) not in args.platform:
            raise ValueError("--bios 指定的平台不在 --platform 中")
        args.firmware.append((platform(slug), filename))
    args.mapping = {}
    for pair in args.map:
        folder, sep, slug = pair.partition("=")
        if not sep or not folder:
            raise ValueError("--map 应为 文件夹名=平台")
        args.mapping[folder.casefold()] = platform(slug)
    if args.donor and not args.dat:
        raise ValueError("--donor 需和 --dat 一起使用")
    args.donor = [d.resolve(strict=True) for d in args.donor]
    for d in args.donor:
        if args.library.is_relative_to(d) or d.is_relative_to(args.library):
            raise ValueError("额外街机目录和目标库不可重叠")
    if args.dat:
        args.dat = args.dat.resolve(strict=True)
    if not args.report:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        args.report = Path(os.getenv("BRIDGE_REPORTS", ".")) / f"pegasus-{args.mode}-{stamp}.html"
    args.report = args.report.resolve()
    if args.report.suffix.lower() not in (".html", ".json"):
        raise ValueError("报告扩展名必须是 .html 或 .json")
    if any(args.report.is_relative_to(d) for d in [args.source, args.library, *args.donor]):
        raise ValueError("请把报告存放在源目录、依赖目录和目标库之外")


def progress(i, total, title):
    if i in (1, total) or i % 25 == 0 or sys.stderr.isatty():
        print(f"[{i}/{total}] {title}", file=sys.stderr, flush=True)


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        validate(args)
        if args.report.exists():
            raise ValueError(f"报告文件已存在，改用新文件名 {args.report}")
        print("正在读取天马配置并检查文件…", file=sys.stderr, flush=True)
        issues = []
        rows = scan(args, issues)
        free = space(args.library)
        need = sum(row.need for row in rows)
        if not args.no_metadata:
            for slug in sorted({r.platform for r in rows if r.status != "skip" and r.kind == "roms"}):
                try:
                    gamelist(args.library, slug)
                except ERRORS as exc:
                    issues.append(f"{slug} 已有元数据有误，将保留原文件，{exc}")
        if need > free:
            issues.append(f"可用空间不足，需 {amount(need)}，可用 {amount(free)}")
        rc = 0
        with args.report.open("x", encoding="utf-8") as stream:
            if args.mode == "apply":
                try:
                    if need <= free:
                        execute(rows, args, issues, progress)
                    else:
                        rc = 2
                except KeyboardInterrupt:
                    issues.append("操作中断，已完成的游戏保留。可用相同参数重跑。")
                    rc = 130
                except ERRORS as e:
                    issues.append(str(e))
                    rc = 2
            data = summary(args, rows, issues, free)
            save(stream, data)
        print("　".join(f"{STATES[k]} {v}" for k, v in data["counts"].items()))
        print(f"预计新增 {amount(need)}　初始可用 {amount(free)}")
        if issues or any(r.notes for r in rows):
            print("请查看报告中的备注和警告。")
            for issue in issues[:6]:
                print(issue, file=sys.stderr)
        print(f"报告 {args.report}")
        if args.mode == "apply" and not rc:
            if any(r.status == "error" for r in rows) or any("元数据未合并" in x for x in issues):
                return 3
            if not any(r.status in ("done", "same") for r in rows):
                return 2
        return rc
    except ERRORS as e:
        print(f"未完成：{e}", file=sys.stderr)
        return 2


def entry():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) > 1 or not sys.stdin.isatty():
        return main()
    print(f"Pegasus Bridge {__version__}　天马 G → RomM\n默认先预览，源目录只读。")
    try:
        src = input("天马 G 目录：").strip(' "')
        dest = input("RomM library 目录：").strip(' "')
        if not src or not dest:
            return 2
        argv = ["--source", src, "--library", dest]
        slug = input("平台（首次推荐 gba，多个用逗号，留空选全部）：").strip()
        if slug:
            argv += ["--platform", slug]
        dat = input("街机 XML DAT（留空跳过街机）：").strip(' "')
        if dat:
            argv += ["--dat", dat]
        rc = main(["plan", *argv])
        if not rc and input("核对报告后输入 APPLY 执行，其他输入退出：").strip() == "APPLY":
            rc = main(["apply", *argv])
        input("按回车退出。")
        return rc
    except (EOFError, KeyboardInterrupt):
        return 130
