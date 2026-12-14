"""NAS preflight and opt-in deployment. Never scans, imports or changes game files."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
import time
import urllib.request

from pegasus_bridge.catalog import discover

ROOT = Path(__file__).resolve().parent
PROJECT = "pegasus-romm"
KEYS = ("DB_PASSWORD", "DB_ROOT_PASSWORD", "AUTH_SECRET")
LOCAL = tuple(ipaddress.ip_network(n) for n in
              ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8"))
MARKER = "# Managed by Pegasus Bridge deploy.py"


def require(ok, hint):
    if not ok:
        raise ValueError(hint)


def docker(*args, cwd=None):
    # Avoid ambient overrides, especially a second project's .env or a shell DB password.
    env = os.environ.copy()
    for k in list(env):
        if k.startswith("COMPOSE_") or k in {
            "NAS_IP", "ROMM_PORT", "ROMM_LIBRARY", "ROMM_CONFIG", "ROMM_ASSETS",
            "PEGASUS_SOURCE", "PUID", "PGID", "TZ", *KEYS
        }:
            del env[k]
    result = subprocess.run(["docker", *args], cwd=cwd, env=env, capture_output=True,
                            encoding="utf8", errors="replace")
    if result.returncode:
        # Compose and engine output can include credentials. Do not print raw diagnostics.
        actions = ("build", "up", "run", "config", "version", "inspect", "info", "ls", "ps")
        action = next((a for a in actions if a in args), args[0])
        raise ValueError(f"Docker {action} 失败，退出码 {result.returncode}。检查本机引擎、挂载权限和镜像。")
    return result.stdout.strip()


def compose(folder, *args):
    return docker("compose", "--env-file", ".env", "-f", "compose.yaml", *args, cwd=folder)


def check_port(host, port):
    with socket.socket() as probe:
        probe.bind((host, port))


def wait_ready(url):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    until = time.monotonic() + 240
    while time.monotonic() < until:
        try:
            with opener.open(url + "/api/heartbeat", timeout=4) as r:
                if r.status == 200 and r.geturl() == url + "/api/heartbeat":
                    payload = json.loads(r.read(2_000_000))
                    if isinstance(payload, dict) and payload.get("SYSTEM", {}).get("VERSION"):
                        return
        except (OSError, ValueError, AttributeError):
            pass
        time.sleep(3)
    raise ValueError("RomM 心跳超时。保留环境文件和数据，检查服务状态及脱敏日志后重试。")


def directory(value):
    path = Path(value)
    require(path.is_absolute(), "目录参数需要本机绝对路径")
    path = path.resolve()
    require(path.parent != path and (not path.exists() or path.is_dir()), f"请检查目录 {path}")
    require(not re.search(r"[\x00-\x1f'$]", str(path)), "自动配置路径不能包含控制字符、单引号或美元符号")
    return path


def independent(paths):
    for i, a in enumerate(paths):
        for b in paths[:i]:
            same = a.exists() and b.exists() and a.samefile(b)
            require(not (same or a.is_relative_to(b) or b.is_relative_to(a)),
                    f"目录不可相同或互相包含，检查 {a} 与 {b}")


def check_env(path, values, private=False):
    require(not path.is_symlink(), f"拒绝符号链接 {path}")
    if not path.exists():
        return False
    failure = f"{path} 已存在且与本次参数不符或不是本工具创建。保留原文件，请核对图文手册。"
    require(path.is_file(), failure)
    lines = path.read_text("utf-8").splitlines()
    require(lines and lines[0] == MARKER, failure)
    fields = {}
    for row in lines[1:]:
        key, sep, value = row.partition("=")
        require(sep and key not in fields, failure)
        fields[key] = value
    if private:
        keys = [fields.pop(key, "") for key in KEYS]
        require(len(set(keys)) == 3 and all(re.fullmatch("[0-9a-f]{64}", v) for v in keys), failure)
    require(fields == values, failure)
    return True


def write_env(path, values, private=False):
    if check_env(path, values, private):
        return
    rows = dict(values)
    if private:
        rows.update({key: secrets.token_hex(32) for key in KEYS})
    data = MARKER + "\n" + "".join(f"{key}={value}\n" for key, value in rows.items())
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf8", newline="\n") as f:
        f.write(data)


def mkdir(path, owner=None):
    if path.is_dir():
        return
    path.mkdir(parents=True)
    # Never change ownership of pre-existing NAS folders or their contents.
    if owner and getattr(os, "geteuid", lambda: -1)() == 0:
        os.chown(path, *owner)


def check_existing(name, library):
    require(name and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", name),
            "复用时用 --container 指定现有 RomM 容器")
    require(library.is_dir() and (library / "roms").is_dir(), "需要已存在的 library/roms 结构")
    running = docker("inspect", "--type", "container", "--format", "{{.State.Running}}", name)
    require(running == "true", "指定的 RomM 未在运行")
    mounts = json.loads(docker("inspect", "--type", "container", "--format", "{{json .Mounts}}", name))
    target = next((m for m in mounts if m["Destination"] == "/romm/library"), {})
    require(target.get("Type") == "bind" and Path(target["Source"]).samefile(library),
            "容器 /romm/library 没有绑定到指定的宿主机目录，请核对挂载")
    require(not any(m["Destination"].startswith("/romm/library/") for m in mounts),
            "发现嵌套挂载，请先核对实际游戏库结构")


def check_new(stack, opts, library, assets, config):
    require(opts.host and not opts.container, "新装须指定 --host 为 NAS 局域网 IPv4，不接受 --container")
    ip = ipaddress.IPv4Address(opts.host)
    require(any(ip in net for net in LOCAL), "仅允许局域网私有地址或本机回环地址")
    require(1 <= opts.port <= 65535, "端口须在 1 到 65535 之间")
    values = dict(NAS_IP=str(ip), ROMM_PORT=str(opts.port), TZ="Asia/Shanghai",
                  ROMM_LIBRARY=quoted(library), ROMM_ASSETS=quoted(assets), ROMM_CONFIG=quoted(config))
    known = check_env(stack / ".env", values, private=True)
    label = "label=com.docker.compose.project=" + PROJECT
    ids = docker("ps", "-aq", "--filter", label).splitlines()
    volumes = docker("volume", "ls", "-q", "--filter", label)
    require(known or not (ids or volumes), "发现同名项目或数据卷，请复用已有服务或恢复原配置")
    if not known:
        for folder in (config, assets, library):
            if folder.exists():
                for child in folder.iterdir():
                    require(child == library / "roms" and child.is_dir() and not any(child.iterdir()),
                            f"新装目录 {folder} 中已有数据，请先确认原有服务和备份")
    live = False
    for cid in ids:
        working = docker("inspect", "--format",
                         '{{index .Config.Labels "com.docker.compose.project.working_dir"}}', cid)
        require(working and Path(working).resolve() == stack, "同名 Compose 项目来自其他目录")
        state = docker("inspect", "--format",
                       '{{index .Config.Labels "com.docker.compose.service"}} {{.State.Running}}', cid)
        live |= state == "romm true"
    if not live:
        check_port(opts.host, opts.port)
    return values


def quoted(path):
    return "'" + path.as_posix() + "'"


def run(opts):
    stack = ROOT / "examples" / "romm"
    data = ROOT / "data"
    library = directory(opts.library)
    source = directory(opts.source) if opts.source else None
    fresh = opts.mode == "new"
    require(library.name.lower() != "roms", "--library 指向 roms 的父目录")
    require(not (library / "roms").is_symlink(), "请核对 roms 的实际挂载位置")
    directories = [ROOT.resolve(), library]
    if fresh:
        assets = directory(library.parent / "assets")
        config = directory(library.parent / "config")
        directories.extend([assets, config])
    if source:
        require(source.is_dir(), "--source 不存在，请先确认共享已挂载")
        require(not data.is_symlink() and (not data.exists() or data.is_dir()), "data 需为独立目录")
        directories.append(source)
        uid = opts.uid if opts.uid is not None else getattr(os, "getuid", lambda: 0)()
        gid = opts.gid if opts.gid is not None else getattr(os, "getgid", lambda: 0)()
        require(uid > 0 and gid >= 0, "请指定有目标目录写权限的非 root --uid 和对应 --gid")
        bridge = dict(PEGASUS_SOURCE=quoted(source), ROMM_LIBRARY=quoted(library),
                      PUID=str(uid), PGID=str(gid))
        check_env(ROOT / ".env", bridge)
    independent(directories)
    if source:
        require(next(discover(source, lambda _: None), None) is not None,
                "未发现天马元数据，请检查来源、挂载和读取权限")
    endpoint = os.getenv("DOCKER_HOST") or docker("context", "inspect", "--format",
                                                   '{{(index .Endpoints "docker").Host}}')
    require(endpoint.startswith("unix://") and not os.getenv("DOCKER_CONTEXT"),
            "请在 NAS 上使用本地 Unix socket 的 Docker 上下文，移除远程覆盖变量")
    docker("info", "--format", "{{.ServerVersion}}")
    docker("compose", "version", "--short")
    result = {"mode": opts.mode, "executed": opts.execute, "library": str(library),
              "bridge": bool(source), "migration": "not_started"}
    if fresh:
        values = check_new(stack, opts, library, assets, config)
        result["url"] = f"http://{opts.host}:{opts.port}"
    else:
        require(not opts.host, "复用容器不接受 --host")
        check_existing(opts.container, library)
        result["container"] = opts.container
    if not opts.execute:
        return result
    if fresh:
        owner = (uid, gid) if source else None
        mkdir(library, owner)
        mkdir(library / "roms", owner)
        mkdir(assets)
        mkdir(config)
        write_env(stack / ".env", values, private=True)
        compose(stack, "config", "--quiet")
    if source:
        mkdir(data, (uid, gid))
        write_env(ROOT / ".env", bridge)
        compose(ROOT, "config", "--quiet")
        compose(ROOT, "build", "bridge")
        compose(ROOT, "run", "--rm", "-T", "--no-deps", "--entrypoint", "sh", "bridge", "-c",
                "test -r /source && test -x /source && test ! -w /source && "
                "test -w /library && test -w /library/roms && test -w /data")
    if fresh:
        compose(stack, "up", "-d")
        wait_ready(result["url"])
        result["heartbeat"] = "ok"
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description="检查或部署 NAS 上的 RomM 与 Pegasus Bridge。不会迁入游戏。")
    p.add_argument("--mode", choices=["new", "existing"], required=True, help="新装或复用")
    p.add_argument("--library", required=True, help="NAS 上 library 的绝对路径")
    p.add_argument("--source", help="NAS 上天马 G 的绝对路径。省略时不构建迁移工具")
    p.add_argument("--host", help="新装时绑定的 NAS 局域网 IPv4")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--container", help="复用时已运行的 RomM 容器名")
    p.add_argument("--uid", type=int, help="迁移用户的非 root UID")
    p.add_argument("--gid", type=int, help="迁移用户所属 GID")
    p.add_argument("--execute", action="store_true", help="执行部署。默认只做只读检查")
    try:
        result = run(p.parse_args(argv))
    except (ValueError, OSError, RuntimeError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
