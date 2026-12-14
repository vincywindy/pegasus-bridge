# 怀旧游戏党的福音，随时随地，任何设备打开网页即玩，还能同步存档！

<img src="docs/images/lulu.png" width="180" align="right" alt="薄荷色头发的小精灵交了450的璐璐，戴着一枚写有 450 的游戏代币，举手打招呼">

**Pegasus Bridge v1.0.1 · 天马 G → RomM**

有一个开源项目叫 RomM，能帮你管理 NAS 上的游戏。你可以直接在浏览器里玩，存档同步后，再用掌机继续。接下来，我们随便挑一款 GBA 游戏，看看怎么玩。

小精灵主持人[交了450的璐璐](docs/lulu.md)会先在 [RomM 官方演示站](https://demo.romm.app/) 打开《Anguna》，再讲解如何用 Pegasus Bridge 迁入自己的天马 G 收藏，在安卓掌机上接着玩。

这里的“任何设备”指能访问你家 RomM、浏览器支持对应核心且性能足够的设备。网页通过 **EmulatorJS 在当前设备运行游戏**，按键和画面在本机处理，无需部署串流服务。不同平台、固件和存档格式的兼容性见[图文教程](docs/guide.md)。

[下载程序与 Docker 镜像](https://github.com/vincywindy/pegasus-bridge/releases/latest) · [图文教程](docs/guide.md) · [让 AI 部署](docs/guide.md#ai-部署手册) · [街机修复](docs/arcade.md) · [设计方案](docs/design.md)

<br clear="right">

## 让 AI 帮你部署

把[可直接读取的图文教程](https://raw.githubusercontent.com/vincywindy/pegasus-bridge/v1.0.1/docs/guide.md)发给能操作你电脑或 NAS 的 AI，告诉它原包在哪里、要用哪台 NAS，以及是否要试迁一款游戏。也可以下载 Release 中的 `Pegasus-Bridge-Guide.html`，点“复制部署指令”。离线页面可以直接导出随版本发布的 Markdown。

> 请阅读 https://raw.githubusercontent.com/vincywindy/pegasus-bridge/v1.0.1/docs/guide.md 的 AI 部署手册，在已授权的 NAS 上复用或部署 RomM。先核对路径、权限、端口和已有数据。只部署并预览，保留所有原文件。请返回实际服务地址、报告位置及验收结果。

NAS 上装有 Python 3.11+ 和本机 Docker Compose 时，可从源码或程序包根目录运行 `python3 deploy.py --help`。默认只检查，带 `--execute` 才会生成配置并部署。脚本支持新装和核对现有容器，**不会运行游戏迁移**。NAS 没有 Python 时，手册也提供直接使用 Compose 的完整路径。首次创建管理员和掌机授权需由本人完成。

![EmulatorJS 让浏览器本地运行游戏。独立的服务器串流模式会持续发送画面和声音并接收玩家操作。](docs/images/play-or-stream.svg)

## 迁移工具负责哪一步

Pegasus Bridge 把天马 G 整合包中的游戏、中文名、简介和封面复制到 RomM 标准目录。先生成可筛选的预览报告，再按选定的平台和标题复制。街机可按匹配的 DAT 从本地 ZIP 补齐依赖。天马配置有问题时给出警告，原文件保持不变。工具无需 RomM 密码。

可先下载[迁移预览](examples/reports/plan.html)和[执行结果](examples/reports/apply.html)，用浏览器打开。这个合成样本中有三个可复制的文件和一个错误引用，点游戏名能看到对应的配置行号。

迁移后，RomM 提供游戏库和存档服务，浏览器用 [EmulatorJS](https://docs.romm.app/5.5.0/using/in-browser-play/emulatorjs/) 开玩，安卓掌机用 [Argosy Launcher](https://github.com/rommapp/argosy-launcher) 选同一版本下载和续玩。网页游玩时 NAS 无需逐帧模拟游戏。[服务器串流](https://docs.romm.app/5.5.0/using/emulator-streaming/) 是另一项需单独部署的功能。

| [RomM 官方演示站](https://demo.romm.app/) · 点“开始游玩” | Argosy 安卓向导 · 选“登录 RomM” |
| --- | --- |
| ![RomM 里的 GBA 游戏详情页](docs/images/romm-game.jpg) | ![MuMu Android 12 中的 Argosy 启动引导](docs/images/android-login.jpg) |

两张图分别展示网页和安卓的实际入口。首次配对、网页存档和回传检查见[图文教程第 4–6 节](docs/guide.md)。

## 先让一款游戏跑通

1. 备份已有库和存档。确认天马目录含有 `metadata.pegasus.txt`，目标指向 RomM 的 `/romm/library` 对应宿主机目录。工具使用 [RomM 结构 A](https://docs.romm.app/5.5.0/getting-started/folder-structure/)，会在下面创建 `roms/<平台>`。
2. 把下面的“海岛探险”换成天马配置里 `game:` 后的完整游戏名，运行 `plan`。核对目标路径、匹配条数和警告。若同平台有同名条目，可能选中多个。正式复制时保留同样的筛选条件。
3. 执行 `apply`。结束后在 RomM 扫描新游戏，选择 **ES-DE / gamelist.xml**。网页用游戏自己的菜单保存，等服务器出现新存档。掌机登录同一账号，在 Argosy 打开 **Sync saves**，下载相同版本并读取。

### 原包在电脑，NAS 开了共享

下载对应平台的原生压缩包，解压后在其中打开终端。Windows 也可以双击 EXE 跟着提示预览整个平台，确认时输入 `APPLY`。想按标题筛选时请使用以下命令。

~~~powershell
.\pegasus-bridge.exe plan --source "D:\Pegasus G" --library "R:\romm\library" --platform gba --title "海岛探险"
# 先看预览报告，确认目标、数量和空间后，再单独运行下一行
.\pegasus-bridge.exe apply --source "D:\Pegasus G" --library "R:\romm\library" --platform gba --title "海岛探险"
~~~

macOS 或 Linux 可使用已挂载的 SMB / NFS 路径。

~~~sh
./pegasus-bridge plan --source "/mnt/pegasus" --library "/mnt/romm/library" --platform gba --title "海岛探险"
# 先看预览报告，确认目标、数量和空间后，再单独运行下一行
./pegasus-bridge apply --source "/mnt/pegasus" --library "/mnt/romm/library" --platform gba --title "海岛探险"
~~~

首次运行请检查发布页的 SHA-256。程序未做商业代码签名。也可直接在源码根目录用 Python 3.11 或以上版本运行 `python -m pegasus_bridge --help`，运行时只需标准库。

### 原包和 RomM 都在 NAS

下载源码或原生程序包，解压后进入含有 `compose.yaml` 的目录。新建 `data/`，把 `.env.example` 复制为 `.env`。填写宿主机上的 `PEGASUS_SOURCE` 与 `ROMM_LIBRARY` 绝对路径，以及能写目标和 data 目录的 `PUID`、`PGID`。这两个挂载目录应事先建好且互不包含。不要把多个挂载别名指向同一位置。

~~~sh
mkdir -p data
test -e .env || cp .env.example .env
# 编辑 .env 后再继续
docker compose build bridge
docker compose run --rm bridge plan --platform gba --title "海岛探险"
# 打开 data/pegasus-plan-*.html，核对后执行
docker compose run --rm bridge apply --platform gba --title "海岛探险"
~~~

离线 NAS 可从 Release 下载适合 CPU 的 `pegasus-bridge-docker-linux-x64.tar.gz` 或 `pegasus-bridge-docker-linux-arm64.tar.gz`，用 `docker load -i 文件名` 代替上面的 build 步骤。镜像名为 `pegasus-bridge:1`。根目录的 Compose 仅运行一次性任务，使用只读源挂载并关闭容器网络。新装 RomM 可另看 [RomM 示例](examples/romm/compose.yaml) 和[启动步骤](docs/guide.md)。

## 按自己的整合包调整

| 选项 | 行为 |
| --- | --- |
| `--platform gba,nes,snes` | 仅选这些平台。省略会扫描全部可识别平台。平台名用 [RomM slug](https://docs.romm.app/5.5.0/platforms/supported-platforms/)，支持范围见[映射表](pegasus_bridge/catalog.py)。 |
| `--title "海岛探险"` | 按配置中的完整游戏名筛选，忽略英文字母大小写，可重复指定。跑通单款后，去掉本项并重新预览可扩展到整个平台。 |
| `--map "我的收藏=ps2"` | 显式指定天马目录名和目标平台。不会修改原配置。 |
| `--platform fbneo --dat /data/fbneo.dat` | 按对应核心的 XML DAT 从本地 ZIP 补齐芯片。自动查找街机目录、RetroArch/system、bios 等。MAME 另跑一轮。 |
| `--donor /source/shared` | 追加街机共享 ZIP 目录，可多次指定。容器内要用容器可见路径。 |
| `--arcade-copy` | 明确选择原样复制街机 ZIP，适用于已自行核验的独立包。和 DAT 互斥。两者都没给时跳过街机并告警。 |
| `--bios "gba=RetroArch/system/gba_bios.bin"` | 将自备的指定固件复制到 `bios/gba/`。可重复指定，路径相对源目录。只复制文件，不判断真伪或兼容性。 |
| `--cheats` | 同目录同名的 .cht 或 FBNeo .ini 跟随游戏放入 cheat 子目录。不会自动启用金手指。 |
| `--no-metadata` | 只处理游戏和指定附件，保留目标原有资料。 |
| `--report 新文件.json` | 输出机器可读清单，或指定新 .html。报告须放在来源和游戏库之外，可能包含个人路径。 |

## 它会写什么

- `plan` 只写新报告，默认在当前目录生成 `pegasus-plan-时间戳.html`。Docker 下报告写在 `data/`。展开标题可看源配置行号及文件名。
- `apply` 重新扫描当前文件，再按游戏暂存和验证。对已存在的同路径文件核对 SHA-256，内容不同就保留旧文件并报告。中断后可用同样参数重跑，按游戏恢复。运行中避免同时修改源、目标或让 RomM 自动扫描。
- 单文件通常以游戏标题命名。仅含一个可识别卡带的 ZIP 可直接解出游戏数据。多文件游戏保留相对结构，街机保留 ZIP 驱动短名。改版与原版分开，不猜测归属。无效配置、断链列表、歧义压缩包和不能可靠修复的街机会被跳过。
- 封面复制到 `covers/`。新路径追加到 `gamelist.xml`，已有条目保留，变更前的原文件留在 `library/.pegasus-backups/`。不修改数据库、RomM 配置或天马原包。旧库如果使用不同命名规则，可能产生同游戏的不同副本。
- 退出码 0 表示预览完成或至少一个项目处理成功，**仍可能有跳过项**。2 表示参数、空间、锁定或无可执行项目等问题。3 表示复制、比对或元数据合并有失败。130 表示用户中断。

## 边界和验证

目前按配置中显式的 `game` 和 `file/files` 迁移。仅靠扩展名自动发现的游戏、7z 街机、复杂启动脚本、加密镜像解密、外部 CHD 的自动补齐及整包个人存档搬运均不支持。不下载或附带 ROM、BIOS、芯片、DAT 或商业游戏素材。请只使用自己有权处理的文件。

迁移成功不保证特定核心能玩，也不保证跨核心即时状态兼容。优先用游戏内存档，在同一 ROM、账号和存档频道上验证网页 → 掌机 → 网页。[排错和回退方案](docs/design.md)包含中断处理和资料恢复说明。

~~~sh
python -m unittest discover -s tests -v
~~~

GitHub Actions 在 Windows x64、Linux x64 / ARM64、macOS Intel / Apple Silicon 打包并运行合成样本。两个 Linux 任务还构建和验证原生架构 Docker 镜像。发布标签触发 Release 与校验清单生成。开源协议为 [MIT](LICENSE)。
