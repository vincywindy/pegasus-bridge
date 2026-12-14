# 怀旧游戏党的福音，随时随地，任何设备打开网页即玩，还能同步存档！

<img src="images/lulu.png" width="204" align="right" alt="装饰插图">

有一个开源项目叫 RomM，能帮你管理 NAS 上的游戏。你可以直接在浏览器里玩，存档同步后，再用掌机继续。接下来，我们随便挑一款 GBA 游戏，看看怎么玩。

就选 [RomM 官方演示站](https://demo.romm.app/) 里的《Anguna》。打开“平台”，进入 Game Boy Advance，点《Anguna》的封面，再点“开始游玩”。第一次没有存档，直接点“游玩”就能进入游戏。第 4 节有这几步的实际截图。

要验证存档同步，请在自己的 RomM 里选一款**有游戏内存档**的游戏。比如网页打到第三关，掌机接着玩到第四关，再回网页读出第四关。确认两边都能读到进度，再搬几 TB 的收藏。

**自己操作**时，新建 RomM 从第 1 节开始，已有 RomM 直接看第 2 节。第 3 节处理街机依赖，第 4 节介绍网页游玩，第 5、6 节介绍掌机和存档。

**让 AI 部署**时，把这份图文或[原始 Markdown](https://raw.githubusercontent.com/vincywindy/pegasus-bridge/v1.0.1/docs/guide.md)交给能操作你的电脑或 NAS 的 AI，连同下面这段指令一起发送。如需试迁，在指令末尾补充“预览通过后，允许试迁一款 GBA 游戏并验证文件和中文资料”。[AI 部署手册](#ai-部署手册)在文末，含可执行命令和验收办法。

> 请按文末的 AI 部署手册直接执行。复用现有 RomM，没有时在 NAS 新建。如果已提供天马 G 原包，以只读方式检查并预览。默认只部署和预览，未明确授权时不迁入游戏。核对服务状态和访问地址。自动发现环境并处理常规设置。只询问无法判断的目标、路径或必要授权。不要修改天马配置、覆盖冲突文件、公开服务或全库迁移。最后给我局域网地址、报告位置、已验证结果和仍需本人完成的操作。

<br clear="right">

### 同样在网页里玩，按下跳跃键后发生了什么？

**这里用的是浏览器本地模拟。** 假设你用一台笔记本打开 GBA 游戏，家里的 NAS 负责把文件送到笔记本。按下跳跃键时，笔记本自己计算角色跳多高、何时落地，也在本机生成声音和画面。

![本地模拟在浏览器里处理按键和画面。服务器串流把每次按键传回服务器，再把画面和声音送回设备。](images/play-or-stream.svg)

1. **点“开始游玩”。** RomM 打开 EmulatorJS 播放器。浏览器加载这款游戏的文件（ROM）、模拟器核心、必要的固件和你选中的存档。核心是模拟游戏机的软件，已编译成浏览器能执行的 WebAssembly。第一次加载要花些时间，缓存可用时下次会快一些。
2. **按键和画面留在本机。** 普通单人游玩无需把每次按键传回 NAS，也不用持续接收服务器生成的画面。若游戏已经载入却跑得慢，可以先换浏览器、换核心，或者试一台性能更好的设备。
3. **在游戏里保存。** 存档通过网络写回 RomM。掌机从同一账号下载相同版本的游戏，取回这份进度，再由掌机本地的模拟器继续运行。换设备前先确认进度已上传。

**服务器串流是另一项可选功能。** 例如另配一台性能足够的服务器运行 PS2 模拟器，浏览器持续播放它发来的画面和声音，把你的按键传回去。网络延迟会直接影响手感。这套方案要额外部署串流服务，本文的 RomM 示例没有启用它。

“任何设备”有三个前提。设备能访问你的 RomM，浏览器支持相应平台的核心，设备性能也要够用。可以先试 GBA、FC 或 SFC。PS2 可以入库，但这一版 EmulatorJS 没有 PS2 核心。网页玩 PSP 还需要 HTTPS 和跨源隔离。示例用家庭局域网，出门后要有自己已配置好的远程访问方式。准备离线玩时，先在掌机上下载并启动一次。

官方依据见 [RomM 网页核心与缓存](https://docs.romm.app/5.5.0/using/in-browser-play/emulatorjs/)、[EmulatorJS 的浏览器支持](https://emulatorjs.org/docs/getting-started/) 和 [RomM 服务器串流](https://docs.romm.app/5.5.0/using/emulator-streaming/)。

### 从天马 G 到掌机，需要哪些东西？

![天马 G 源文件经 Pegasus Bridge 复制到 NAS，网页和安卓掌机分别与 RomM 同步](images/overview.svg)

工具命令按 **Pegasus Bridge v1.0.1** 编写，部署示例采用 [RomM 5.5.2](https://github.com/rommapp/romm/releases/tag/5.5.2) 和 [Argosy Launcher 3.5.0](https://github.com/rommapp/argosy-launcher/releases/tag/v3.5.0)。下文会标明实际截图与操作示意，菜单和译名可能因版本而异。

| 你的情况 | 如何运行工具 | 传输路线 |
| --- | --- | --- |
| 天马 G 在电脑，RomM 在 NAS | 电脑运行可执行文件 | 本地硬盘 → NAS 的 SMB 共享 |
| 原包和 RomM 都在 NAS | 在 NAS 运行一次性 Docker 任务 | NAS 内部读写，无需经过电脑 |
| 两边分别在不同 NAS | 先把来源共享挂到目标 NAS，再用 Docker | 来源 NAS → 目标 NAS |

Pegasus Bridge 整理游戏和本地资料。**存档同步由 RomM 和 Argosy 完成**。天马 G 原有模拟器的个人进度需要另行导入，见第 6 节。

## 1　在 NAS 上启动 RomM

### 先分清两个项目

解压随附的工具包或从 [Pegasus Bridge 发布页](https://github.com/vincywindy/pegasus-bridge/releases/latest) 下载源码，找到含有 `compose.yaml` 和 `examples` 的项目根目录。NAS 上的 Docker 和 Compose 应已能使用。以下步骤以家庭局域网为例。

| 工作目录 | 作用 | 操作结束后 |
| --- | --- | --- |
| `examples/romm/` | [RomM 服务与数据库](../examples/romm/compose.yaml)，有独立的 [.env.example](../examples/romm/.env.example) | 持续运行 |
| 项目根目录 | [Pegasus Bridge](../README.md) 迁移任务，使用根目录自己的 `.env` | 每次跑完就退出 |

**已有 RomM 就复用现有服务**。找到 NAS 上映射到 `/romm/library` 的文件夹，确认结构为 `library/roms/平台/游戏`。如使用自定义目录或旧式 `library/平台/roms`，先用独立测试库核对结构。保留现有数据库、游戏库、配置和存档的备份。

### 新用户按以下顺序操作

1. 在 NAS 创建 `/volume1/games/romm/library/roms`、`/volume1/games/romm/assets`、`/volume1/games/romm/config`。路径可以替换。检查容器有对应读写权限。`assets` 用来保存个人存档等数据。
2. 进入 `examples/romm/`。将 `.env.example` 复制为同一目录下的 `.env`，把 `NAS_IP` 换成 NAS 当前的局域网 IPv4 地址，填好 `ROMM_LIBRARY`、`ROMM_ASSETS`、`ROMM_CONFIG`。默认使用 `8080` 端口。如已被占用，改 `ROMM_PORT`。
3. 分别运行三次 `openssl rand -hex 32`，将**三个不同的随机值**依次填入 `DB_PASSWORD`、`DB_ROOT_PASSWORD` 和 `AUTH_SECRET`。不要公开 `.env`。保留第一次启动用的值，重启时无需重新生成。
4. 在该目录运行以下命令。第一条没有报错再继续。

~~~sh
docker compose config --quiet
docker compose up -d
docker compose ps
~~~

5. 等 `db` 健康且 `romm` 运行，在浏览器访问 `http://192.168.1.20:8080`，换成你的地址和端口。完成首次向导并创建管理员。建议另外创建日常游玩的账号，保留浏览游戏、管理本人存档和配对设备的权限。后续网页游玩和掌机配对都用这个账号。

打不开时，从 `examples/romm/` 运行 `docker compose logs --tail 80 romm db`，先检查密码、路径、端口和 NAS 文件夹权限。备份时保留数据库和资源卷，以及 `library`、`assets`、`config` 与密钥。避免执行会删除卷的 `docker compose down -v`。

参考 [官方部署步骤](https://docs.romm.app/latest/getting-started/quick-start/)、[推荐目录结构](https://docs.romm.app/latest/getting-started/folder-structure/) 和 [用户权限](https://docs.romm.app/latest/administration/users-and-roles/)。

## 2　按标题只试一款，再复制整个平台

![示意图。宿主机的 library 目录在工具容器中对应 /library，在 RomM 中对应 /romm/library](images/paths.svg)

**最容易填错的地方是目标目录**。`--library` 指向包含 `roms` 的那一层。检查原包里能找到 `metadata.pegasus.txt` 或 `metadata.txt`，并保留它和 ROM、封面的相对位置。工具优先查看源目录的 `Roms` 子目录。不要把目标放到源里面。确认只迁移有权使用的文件。

例如，以下是一个可识别的配置片段，游戏和图片路径都相对于该配置所在目录。已有天马 G 包无需照抄或改配置。

~~~text
collection: GBA
game: 海岛探险
file: 001.gba
description: 驾船前往下一座小岛。
assets.box_front: media/001/boxFront.png
~~~

### 路线 A · 原包在电脑

在 [发布页](https://github.com/vincywindy/pegasus-bridge/releases/latest) 下载匹配系统和处理器的程序，解压后在程序目录打开终端。将 NAS 的游戏库共享挂到电脑。例如，Windows 的 `R:\romm\library` 应和上图的 NAS 目录指向相同位置。先在资源管理器确认共享已连接。

**只想试一款，先看天马配置里的 `game:`。** 把下面命令中的“海岛探险”替换为你选中的完整标题，保留引号。如果不确定标题，可以先去掉 `--title "海岛探险"` 做一次整个平台的 `plan`，从报告中找到原名，再加回标题筛选。多个同名条目都可能入选。

**想直接预览整个平台时**，在 Windows 双击 `pegasus-bridge.exe`，依次填入天马 G 目录、RomM 的 `library` 目录、平台 `gba`。第一次测试直接回车跳过街机 DAT。先打开生成的预览报告，确认内容后回到窗口输入大写 `APPLY` 才会复制。也可先退出，稍后再运行。把程序放在原包和目标库之外的可写目录，方便保存报告。

**Windows PowerShell**

~~~powershell
.\pegasus-bridge.exe plan --source "D:\Pegasus G" --library "R:\romm\library" --platform gba --title "海岛探险"
~~~

**macOS 或 Linux**

~~~sh
chmod +x ./pegasus-bridge
./pegasus-bridge plan --source "/mnt/pegasus" --library "/mnt/romm/library" --platform gba --title "海岛探险"
~~~

打开当前目录最新的 `pegasus-plan-*.html`。核对平台、匹配条数、预计新增容量、目标路径和跳过原因。确认空间充足并保留余量，暂停可能同时扫描或修改游戏库的其他任务，然后只把命令中的 `plan` 换成 `apply`。以下是 Windows 示例。

~~~powershell
.\pegasus-bridge.exe apply --source "D:\Pegasus G" --library "R:\romm\library" --platform gba --title "海岛探险"
~~~

macOS 或 Linux 使用相同的筛选条件。

~~~sh
./pegasus-bridge apply --source "/mnt/pegasus" --library "/mnt/romm/library" --platform gba --title "海岛探险"
~~~

### 路线 B · 原包在 NAS

回到**项目根目录**。将根目录的 `.env.example` 复制为 `.env`，替换以下路径。来源可用宿主机已挂载的网络共享路径。尽量使用 NAS 内的绝对路径，先确认它们能访问实际文件。

~~~dotenv
PEGASUS_SOURCE=/volume1/games/pegasus
ROMM_LIBRARY=/volume1/games/romm/library
PUID=1000
PGID=1000
~~~

`PUID`、`PGID` 换成 NAS 上执行迁移的用户和组编号，可在该用户的终端分别运行 `id -u` 和 `id -g` 查询。为其授予原包读取权限、游戏库和项目 `data` 目录的写入权限。迁移容器内 `/source` 只读，`/library` 是目标，`/data` 存放报告和自备的 DAT。

先在项目根目录创建报告目录并构建迁移镜像。

~~~sh
mkdir -p data
docker compose build bridge
~~~

如果 NAS 无法联网构建，可提前下载对应架构的 `pegasus-bridge-docker-linux-x64.tar.gz` 或 `pegasus-bridge-docker-linux-arm64.tar.gz`，将其复制到 NAS，用 `docker load -i 文件名` 替代上面的构建命令。仍需准备好 `compose.yaml`、`.env` 和 `data/`。

开始预览。把“海岛探险”替换为天马 `game:` 后的完整游戏名。

~~~sh
docker compose run --rm bridge plan --platform gba --title "海岛探险"
~~~

打开 `data/pegasus-plan-*.html`，按路线 A 的清单核对。确认后再执行复制。

~~~sh
docker compose run --rm bridge apply --platform gba --title "海岛探险"
~~~

### 看懂结果再扩容

**报告里写着“已跳过”，还能继续吗？** 先看具体原因。用四个合成条目预览整个平台时，天马菜单中的《星轨列车》指向 `002.gba`，文件夹里却没有这个文件。报告显示“待复制 3、已跳过 1”。点游戏名能看到源配置和行号，勾选“仅看备注和异常”能集中查看问题。工具保留这条配置，也不会把相邻的 `003.gba` 当作替代品。

[打开预览报告示例](../examples/reports/plan.html) · [打开执行报告示例](../examples/reports/apply.html)

两份报告由工具实际生成。示例使用三份内容相同的 8 MiB 测试文件，合计 24 MiB，所以三份文件的 SHA-256 相同。没有附带可玩的游戏。若在代码托管页看到源码，先下载 HTML 文件，再用浏览器打开。

报告页面的搜索和筛选只影响你看到的行。要限制实际迁移范围，请在 `apply` 中明确保留对应的 `--platform`、`--title` 等参数。

查看最新 `pegasus-apply-*.html`，确认至少一个有效条目已进入 `library/roms/gba/`。工具只读天马配置，缺失或无效的游戏引用会给出警告。可选封面配置有问题时，游戏仍可能迁入。报告可能包含本机路径，分享前先脱敏。

只想先试 GBA，可以跳到第 4 节。等第 6 节的双向读档成功后，再从 `plan` 和 `apply` 两次命令中都去掉 `--title "海岛探险"`，按同样的顺序迁移整个平台。

| 现象 | 下一步 |
| --- | --- |
| 平台下没有游戏 | 确认源目录包含配置和游戏，检查 `collection` 及文件夹名。若配置所在的文件夹叫 `掌机精选` 且全为 GBA，可给两次命令加 `--map "掌机精选=gba"`。见 [参数说明](../README.md)。 |
| 提示找不到游戏或多盘引用 | 按报告查源配置、大小写、实际文件和列表引用。保留警告条目，跳过疑似错配的文件。 |
| SMB 断开、空间不足、无权写入 | 恢复挂载、容量和写权限后，确认路径仍是同一个共享。重跑同一组 `plan`、`apply`，核对已有文件的校验结果。 |
| 已有同名文件或旧的资料索引 | `待比对` 表示执行时还会校验内容，冲突时保留旧文件。合并前的 XML 备份在 `library/.pegasus-backups/`，原索引中已有的同路径条目会保留。 |
| 提示库已锁定 | 确认电脑和 NAS 上都没有其他迁移进程。只有确认上次进程异常结束后，才将 `library/.pegasus-bridge.lock` 移到库外再重试。 |

## 3　给街机补齐父包和 BIOS 依赖

街机整合包常把多个游戏都要用的芯片文件放在共享 ZIP 里。电脑上的模拟器能直接找共享目录，掌机单独下载一个子包后却可能缺件。**DAT 是芯片清单，本身没有游戏数据**。请使用与要运行的 FBNeo 或 MAME 核心版本匹配的 XML DAT，以及自己持有的游戏和依赖 ZIP。

以 FBNeo 为例，把清单放在项目的 `data/fbneo.dat`。假设额外的依赖包放在天马源目录下的 `shared/`。若无该目录，去掉 `--donor /source/shared`。按第 2 节的 NAS 路线准备好容器后执行。

~~~sh
docker compose run --rm bridge plan --platform fbneo --dat /data/fbneo.dat --donor /source/shared
~~~

确认报告中的游戏、依赖和缺件信息，再执行相同范围的迁移。

~~~sh
docker compose run --rm bridge apply --platform fbneo --dat /data/fbneo.dat --donor /source/shared
~~~

电脑上可把第 2 节的 `--platform gba --title "海岛探险"` 换成 `--platform fbneo --dat "D:\DAT\fbneo.dat" --donor "D:\Pegasus G\shared"`。如需单款测试，再加上目标街机的 `--title`。MAME 请分开运行并使用自己的 DAT。没有 DAT 默认跳过街机，只有明确选择 `--arcade-copy` 才会原样复制，依赖需自行核对。

补齐文件后，先在掌机只下载一款试运行。若仍提示 `Romset is unknown`，核对 ZIP 短名、驱动和核心版本。网页核心可能比掌机核心旧。个别核心仍需单独的固件，可通过 RomM 平台的 Firmware 页管理自备文件。参考 [街机处理规则](arcade.md)、[Libretro 街机说明](https://docs.libretro.com/guides/arcade-getting-started/) 和 [RomM 网页模拟器说明](https://docs.romm.app/latest/using/in-browser-play/emulatorjs/)。

## 4　在 RomM 扫描中文资料，先在网页存一档

### 先在自己的 NAS 上建库

1. 等迁移任务结束，以管理员身份打开 RomM 的扫描页。初次只选 GBA，元数据源选 **ES-DE / gamelist.xml**，运行 **Quick**。保留哈希计算。使用天马本地资料无需为这一步申请外部采集服务密钥。
2. 核对扫描结果。打开一款原包中有中文标题、简介和封面的游戏，确认都能显示。若缺资料，检查 `roms/gba/gamelist.xml` 的 `<path>`、`<cover>` 与实际相对路径。需要补扫未匹配项用 **Unmatched**，已匹配的资料需刷新用 **Update**。只改资料时，Quick 可能跳过旧条目。
3. 多个资料源同时使用时，在 RomM 的 `config.yml` 中把 `gamelist` 移到 `scan.priority.metadata` 和 `scan.priority.artwork` 列表前面。保留其他原有项。如果设置了单独的 `scan.priority.cover`，也要确认它的顺序。导入阶段保持 `scan.gamelist.export` 关闭，修改文件前先备份，改完重启 RomM。

更多细节见 [ES-DE 元数据结构](https://docs.romm.app/latest/getting-started/metadata-providers/#es-de-gamelistxml)、[扫描模式](https://docs.romm.app/latest/administration/scanning-and-watcher/) 和 [资料优先级](https://docs.romm.app/latest/reference/configuration-file/#scanprioritymetadata)。

### 跟着网页截图启动游戏

下面四张图来自 [RomM 官方演示站](https://demo.romm.app/) 的中文界面。示例在公共演示账号中实际启动了 GBA 游戏《Anguna》。底部可能出现演示站的更新提示。**请在自己的 RomM 和日常账号中验证存档**，演示站的截图只展示启动流程。

**第一步 · 找平台。** 点顶部“平台”，选择 Game Boy Advance。留意平台名称下方的绿色“可玩”标记。点左下方第一张《Anguna》封面，或在你自己的库中搜索刚迁入的游戏名。

![RomM 网页截图，Game Boy Advance 游戏库左上方有绿色可玩标记，左下角是 Anguna 封面](images/romm-gba.jpg)

**第二步 · 核对游戏版本。** 在详情页检查平台、游戏名和“文件”页。若有多个地区版或汉化版，记下所选文件。点击标题下的“开始游玩”（Play）。以后要查上传时间，可回到这一页的“存档数据”。

![RomM 游戏详情页，标题下面的开始游玩按钮和下方的存档数据标签](images/romm-game.jpg)

**第三步 · 选“存档”。** 上方有“存档”和“状态”两个选项。需要接着玩时，优先选择最新的游戏内存档。图中“所有存档 0”代表首次启动，这时直接点左侧紫色“游玩”即可。这里显示的是演示站的 `autosave` 存档位，RomM 5.5 的同步界面还可能显示频道和快照。

![RomM 启动页有存档与状态切换，未选择存档时可点击左侧游玩从头开始](images/romm-detail.jpg)

**第四步 · 进入游戏。** 等待核心和游戏文件加载。下图为浏览器实际运行的标题画面。首次游玩选 **NEW GAME**，已有存档时再选 **CONTINUE**。如果一款游戏没有网页游玩按钮，检查对应平台是否提供浏览器核心，也可以改在掌机上本地运行。

![EmulatorJS 已在浏览器中运行 Anguna，标题画面下方是 NEW GAME 和 CONTINUE](images/romm-play.jpg)

**第五步 · 留下进度 A。** 在自己的游戏中使用游戏菜单里的“保存”，记下关卡或角色等级。等待几秒，正常退出播放器，确认 RomM 的“存档数据”里出现对应的新记录。若关闭了自动上传，先用 **Sync save**。若界面提示稍后重试，先恢复网络并等上传成功。

## 5　在安卓掌机安装并连接 Argosy Launcher

### 先跟着三张安卓截图进入向导

以下截图来自 MuMu 的 Android 12 环境，安装的是 [Argosy Launcher 3.5.0 官方通用 APK](https://github.com/rommapp/argosy-launcher/releases/tag/v3.5.0)。实测到输入服务器地址这一步，没有登录个人账号。后面的授权和读档步骤依据官方文档编写，需在你自己的设备上验证。

**第一步 · 安装并点“开始”。** 在掌机上打开 [Argosy 官方发布页](https://github.com/rommapp/argosy-launcher/releases/latest)。多数现代安卓掌机选文件名以 `-arm64.apk` 结尾的版本，32 位系统选 `-arm32.apk`，不确定时选不带架构后缀的通用 APK。按系统提示完成安装，再打开 Argosy。若为安装临时授权了浏览器或文件管理器，可在安装完成后撤回该授权。

![MuMu Android 12 内的 Argosy 欢迎页，中间的按钮为“开始”](images/android-welcome.jpg)

**第二步 · 选择“登录 RomM”。** 看到“你的游戏在哪里？”时，选中第一项“登录 RomM”，确认右侧出现对勾，再点右下角“下一步”。下面的“使用本设备上的游戏”会走本地模式，首次设置时会跳过 RomM 存档同步。

![安卓截图。你的游戏在哪里页面已选中登录 RomM，右下角为下一步](images/android-login.jpg)

**第三步 · 填入自己的“服务器地址”。** 先用掌机浏览器打开家里的 RomM。打不开时核对 Wi-Fi、IP、端口和协议。能打开后，将同一地址填入 Argosy，再点右下角“继续”。图中的域名和 IP 是应用给的提示，请替换为实际地址。填 `localhost` 会访问掌机自己。

![安卓截图。登录 RomM 页顶部输入服务器地址，右下角点击继续](images/android-server.jpg)

### 授权、下载和准备存档

![向导设置示意图。选择 RomM 登录、指定掌机本地目录、开启 Sync saves](images/handheld.svg)

1. **配对。** 用已登录日常账号的手机扫描掌机二维码，或点 **Open sign-in page** 打开登录页。核对设备、账号和短码后批准。已完成向导的设备可到 `Settings → RomM → Rom Manager` 重新连接。
2. **指定本地空间。** 根据向导检查文件访问、使用情况和通知权限。`Game folder` 选掌机内部存储或可写的 SD 卡目录，如 `Games/Argosy`。首次测试使用内置模拟器即可。无障碍快捷键、改默认桌面等可选项可稍后再配。
3. **选择存档同步。** 在 `Save sync` 选择 **Sync saves**。完成向导后可在 `Settings → Saves` 检查 **Save Sync**。首次使用建议保留 **Secure Saves** 默认设置。
4. **同步目录并选核心。** 等待首次建库，或在 `Settings → RomM → Sync Library` 手动刷新。同步目录后，按需下载单款游戏。`Settings → Platforms → GBA → Core` 可选核心，两端都有 mGBA 时可优先用它。内置核心首次启动时可能需要联网下载，也可到 `Settings → Built-in Emulator → Manage Cores` 提前下载。
5. **核对游戏版本。** 打开游戏详情，选与网页相同的 ROM 版本，启动时若出现选择就选 **Continue**。看到进度 A 后，再开始玩。出门前让掌机联网完整启动一次，确认游戏、核心和必要固件都已就绪。

另可参考 [安装指引](https://github.com/rommapp/argosy-launcher/wiki/Installation)、[首次向导](https://github.com/rommapp/argosy-launcher/wiki/First-Launch)、[RomM 连接](https://github.com/rommapp/argosy-launcher/wiki/RomM-Integration) 和 [内置核心管理](https://github.com/rommapp/argosy-launcher/wiki/Built-in-Emulation)。

## 6　验证双向同步，处理旧存档和冲突

![在网页保存 A，掌机读出 A 并保存 B，退出后确认服务器收到 B，再从网页读取](images/saves.svg)

**用游戏内存档验证往返。** 跨设备优先选游戏自己写的存档，如 `.sav` 或 `.srm`。即时状态（Save State）保存了模拟器的运行现场，换核心或版本后可能无法读取。RomM 5.5 的 Channel 对应一条进度线，Snapshot 保存该次同步的存档及关联状态。第一次测试让两端使用同一个默认频道。

1. **从网页到掌机。** 网页退出后确认存档 A 已在服务器出现。不要直接恢复掌机里仍在后台运行的旧会话，那会跳过启动前检查。让 Argosy 重新启动游戏，待同步完成后从游戏标题页读取 A。
2. **从掌机到网页。** 推进到容易识别的进度 B，在游戏中保存。内置模拟器默认按 `Start + Select` 打开菜单，选 **Quit Game**。只按 Home 可能让游戏留在后台。等详情页显示 **synced**，再回网页重新启动这款游戏，选择最新存档并确认读到 B。
3. **需要手动同步时。** 在 `Settings → Saves → Manage Save Sync` 找到该游戏，手动触发同步。游戏详情按 Start 可管理存档，检查当前 Channel 和快照的来源设备、时间。若当前用错频道，核对内容后选 **Activate**。离线时先在原设备恢复网络并确认传输完成。
4. **旧存档导入。** 在原模拟器中先进行一次游戏内保存并正常退出。保留原文件备份，在 RomM 对应游戏的存档区上传兼容的存档副本。先在网页选择该存档并确认进度，另存一次后再让掌机同步。导入后只在归档中看到记录时，先核对，再从存档管理器恢复到要用的进度线。不要直接把即时状态改名为 `.sav`。

| 遇到的问题 | 推荐处理 |
| --- | --- |
| 能见到游戏，掌机只显示 New Game | 核对配对账号、ROM 地区或汉化版本、频道、存档时间，以及 `Settings → Saves` 的同步开关。检查服务器上是否真的有游戏内存档。 |
| 掌机提示 pending 或 failed | 先在该掌机确认能访问服务器，手动同步，检查 RomM 的设备与存档写权限。确认成功前，另一端暂缓写入。 |
| 提示两个设备都有新进度 | 5.5 快照模式下优先 **Keep Both**，把两个版本分别保留下来，再通过时间、来源设备和游戏内进度判断。重要进度可固定快照并另存备份。 |
| 外置模拟器存了但读不到 | 查看 `Settings → Platforms → 对应平台 → Storage & Sync → Save Path`。让模拟器和 Argosy 使用同一个可读写目录。RetroArch 的路径来自 `retroarch.cfg`，在 RetroArch 内核对。安卓私有目录可能无法读取。 |
| 有存档但读档失败 | 先备份，重新确认 ROM 和格式，用同类核心验证。旧库缺哈希时跑一次 **Hashes** 扫描。部分格式支持转换，可按 [RomM 存档说明](https://docs.romm.app/latest/using/saves-and-states/) 核对。 |

再看 [Argosy 存档同步](https://github.com/rommapp/argosy-launcher/wiki/Save-Sync)、[游戏内操作](https://github.com/rommapp/argosy-launcher/wiki/Playing-Games) 和 [文件路径](https://github.com/rommapp/argosy-launcher/wiki/Storage-and-Paths)。**把网页读到 B 作为验收标准**，然后按平台逐批迁移，给每个平台保留一份报告和一次抽测记录。

## AI 部署手册

以下步骤供能执行命令的 AI 使用。只在用户指定的设备、目录和授权范围内操作。按用户给出的目标区分“只部署”“部署并预览”“试迁一款”和“指定范围迁移”。只要求部署时，不运行 `apply`。用户已授权试迁时，核对通过后直接执行，无需让用户逐条复制命令。

### A · 先定位设备、游戏库和工程

1. **分清在哪台机器执行。** 确认当前主机、已授权的 NAS 终端或 SSH 会话及 Docker 上下文。仅有电脑端 SMB 共享时，可以向现有库迁移文件，无法据此管理 NAS 容器。需要新建服务又没有 NAS 操作权限时，说明缺哪项连接权限，先在电脑做只读盘点。不要向用户索取明文密码、密钥、令牌或数据库连接串。
2. **只读发现。** 在目标 NAS 上运行下列命令。记录主机架构、用户、Compose 版本、现有项目、端口、容器和镜像。只检查获准访问的共享或应用目录。对候选 RomM 容器只读取必要字段，完整的 `docker inspect` 可能包含密码。

~~~sh
hostname
uname -m
id
docker context show
docker info --format '{{.Name}} {{.OSType}}/{{.Architecture}}'
docker compose version
docker compose ls -a
docker ps -a --format '{{.Names}}  {{.Image}}  {{.Status}}  {{.Ports}}'
~~~

3. **确定最少输入。** 从现有挂载、用户给出的目录和配置文件寻找下表信息。多套 RomM、多个天马包或多个存储池无法辨认时，列出候选项一次询问。未指定游戏时，已授权任选一款可按 E 节自动选择。不要把演示站、文中示例 IP、共享盘符或游戏名当成部署目标。

| 需要确定的值 | 发现方式与默认做法 |
| --- | --- |
| 现有 RomM | 将 `ROMM_ID` 赋为实际容器名，再运行 `docker inspect --format '{{range .Mounts}}{{.Type}} {{.Source}} -> {{.Destination}} rw={{.RW}}{{println}}{{end}}' "$ROMM_ID"` 和 `docker port "$ROMM_ID"`。优先复用已有实例，包括暂时停止的实例。不要在旁边再建同名服务。 |
| `LIB` 游戏库 | 找到挂到 `/romm/library` 的宿主机目录，确认布局是 `roms/平台/游戏`。若是 Docker 命名卷、仅挂了子目录或自定义布局，先核对映射，不能直接向 Docker 内部数据目录写入。新装时在获准的应用数据路径下新建 `library`，`assets` 和 `config` 放在同级。 |
| `SRC` 来源 | 确认能读到 `Roms` 下的 `metadata.pegasus.txt` 或 `metadata.txt` 和所引用的游戏。电脑原包用电脑端原生程序，NAS 原包用迁移容器。共享来自另一台机器时先核实已挂载且仍在线。 |
| `HOST`、`PORT` | 仅新装需要。用 `ip -4 addr show` 等查看本机地址，选掌机能访问的 NAS 局域网 IPv4。用 `ss -ltn`、容器端口和 NAS 面板检查占用，缺少 `ss` 时可用 `netstat -lnt`。优先 8080，占用时选另一个空闲端口并记录。 |
| `RUN_UID`、`RUN_GID` | 使用对来源有读权限、对目标有写权限的 NAS 账号，按 `id -u 用户名` 和 `id -g 用户名` 取值。以 root 登录时也要为迁移容器指定普通用户。不要直接照搬 1000。 |

4. **获取工程。** 优先用已经解压的同版源码或原生程序包。只有本图文时，在源包和目标库之外的可写工作区取得 [v1.0.1 发布包](https://github.com/vincywindy/pegasus-bridge/releases/tag/v1.0.1)，核对发布资产对应的 `SHA256SUMS`，再解压。也可在空工作区按标签取得源码。

~~~sh
git clone --depth 1 --branch v1.0.1 https://github.com/vincywindy/pegasus-bridge.git pegasus-bridge
cd pegasus-bridge
~~~

以下 NAS 命令使用 POSIX shell，工作目录是含 `compose.yaml`、`Dockerfile`、`pegasus_bridge/` 和 `examples/romm/` 的工程根目录。已存在的工作区不要覆盖。离线可将已校验的包复制到目标主机。镜像归档只提供迁移镜像，新装 RomM 仍要能取得 `rommapp/romm:5.5.2` 和 `mariadb:11`。

### B · 安全检查和参数

**先检查，再写入。** 核实 `docker info` 指向目标 NAS，路径使用该主机的绝对路径。在 NAS 上用 `realpath` 或进入目录后执行 `pwd -P`，结合 `findmnt -T`、`df -h` 或 NAS 的挂载信息核对实际存储、配额和可用空间。新建路径先查最近的已存在父目录。来源、目标和工程三者不得相互嵌套或指向同一位置。报告可放工程下的 `data/`，不能在来源、依赖目录或目标库内。容器内的 `/source` 和 `/library` 看不出宿主机路径是否重叠。

检查已有库的备份或快照、是否有活跃扫描或其他写入。选择没有并发写入的时段。对已有文件和目录保持原权限，不递归改属主，不设全员可写。服务绑定指定局域网地址，数据库不发布端口。不要自动开放公网、改防火墙、改代理或升级既有服务。

下面是新装的**示例赋值**，AI 要先用已发现的值替换。旧库额外设置 `ROMM_ID`，`LIB` 用查到的实际挂载路径。电脑原包不在 NAS 侧设置 `SRC`。保持同一 shell 会话，或让执行器在每一步传入相同的非敏感参数。任一命令失败时，先查明原因再继续依赖它的步骤。

~~~sh
SRC='/volume1/games/pegasus'
LIB='/volume1/games/romm/library'
HOST='192.168.1.20'
PORT=8080
RUN_UID=$(id -u)
RUN_GID=$(id -g)
~~~

在独立部署会话中关闭命令追踪，移除可能覆盖两个项目 `.env` 的同名环境变量，不改用户的永久配置。只用 `config --quiet` 检查配置，避免将密钥输出到日志。不要用 `source .env` 执行环境文件。参见 [Compose 环境变量优先级](https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/)。

~~~sh
set +x
unset PEGASUS_SOURCE ROMM_LIBRARY ROMM_CONFIG ROMM_ASSETS PUID PGID
unset NAS_IP ROMM_PORT DB_PASSWORD DB_ROOT_PASSWORD AUTH_SECRET
unset COMPOSE_FILE COMPOSE_PROJECT_NAME COMPOSE_ENV_FILES
~~~

### C · 优先用 deploy.py 自动部署

适用于 **NAS 本机 Docker Compose、Python 3.11 或更高版本**。先执行 `python3 --version` 和 `python3 deploy.py --help`，确认正在使用本版接口。Docker 需使用本机 Unix socket，不支持用远程上下文传入 NAS 路径。脚本拒绝含控制字符、单引号或美元符号的路径。没有脚本、Python 版本不满足或需离线加载镜像时，走 D 节。确认 `RUN_UID`、`RUN_GID` 是已核实的普通账号编号。以下两条路线只选一条。

**全新 RomM，原包也在 NAS。** 先检查计划，核对目录、端口和服务名后，再用相同参数加 `--execute` 执行。若原包仅在电脑，两行都去掉 `--source "$SRC"`，只部署 RomM。

~~~sh
python3 deploy.py --mode new --source "$SRC" --library "$LIB" --host "$HOST" --port "$PORT" --uid "$RUN_UID" --gid "$RUN_GID"
python3 deploy.py --mode new --source "$SRC" --library "$LIB" --host "$HOST" --port "$PORT" --uid "$RUN_UID" --gid "$RUN_GID" --execute
~~~

**已有 RomM，原包也在 NAS。** 目标容器须正在运行，以绑定挂载方式使用 `/romm/library`，下方无嵌套挂载且已有 `roms/`。遇到停机维护的实例先核对状态和启动权限。原包仅在电脑且已有 RomM 时，不用运行部署脚本，检查服务可用性后走 E 节的电脑路线。

~~~sh
python3 deploy.py --mode existing --source "$SRC" --library "$LIB" --container "$ROMM_ID" --uid "$RUN_UID" --gid "$RUN_GID"
python3 deploy.py --mode existing --source "$SRC" --library "$LIB" --container "$ROMM_ID" --uid "$RUN_UID" --gid "$RUN_GID" --execute
~~~

`--execute` 负责部署，**不会迁入游戏**。检查退出码及输出 JSON。预检成功时 `executed=false`，执行成功时 `executed=true`、`migration=not_started`。有来源时应有 `bridge=true`，新装成功时应有 `heartbeat=ok`。成功后跳过 D 节中已完成的生成配置、构建镜像和启动服务步骤，做 D 节末尾的可用性检查，再按授权进入 E 节。中断后先重新发现容器和挂载。脚本只复用自己创建且参数一致的环境文件。已有手工配置走 D 节的复用路径，保留密钥，不能覆盖或重新生成。

### D · 不使用部署脚本时

**新装服务。** 已有 RomM 跳过此段。确认没有同名 `pegasus-romm` 项目、遗留数据库卷或待恢复实例。以下命令仅用于全新的目录，按第 1 节的挂载方案创建文件。`LIB` 需以 `/library` 结尾。示例用单引号保存路径，路径本身有单引号或换行时应按 Compose 规则转义后再写。用本机 OpenSSL 生成三个独立密钥，或改用官方 RomM 镜像中的 Python。密钥只保存在受限的本地文件内。

~~~sh
(
  set -eu
  set +x
  case "$LIB" in /*/library) ;; *) exit 2 ;; esac
  BASE=${LIB%/library}
  cd examples/romm
  test ! -e .env && test ! -L .env || exit 2
  mkdir -p "$LIB/roms" "$BASE/assets" "$BASE/config"
  umask 077
  set -C
  secret() {
    if command -v openssl >/dev/null 2>&1; then
      openssl rand -hex 32
    else
      docker run --rm --entrypoint python3 rommapp/romm:5.5.2 -c 'import secrets; print(secrets.token_hex(32))'
    fi
  }
  DB1=$(secret)
  DB2=$(secret)
  KEY=$(secret)
  test "${#DB1}" = 64 && test "${#DB2}" = 64 && test "${#KEY}" = 64 || exit 2
  {
    printf 'NAS_IP=%s\nROMM_PORT=%s\n' "$HOST" "$PORT"
    printf "ROMM_LIBRARY='%s'\nROMM_ASSETS='%s'\nROMM_CONFIG='%s'\n" "$LIB" "$BASE/assets" "$BASE/config"
    printf 'DB_PASSWORD=%s\nDB_ROOT_PASSWORD=%s\nAUTH_SECRET=%s\n' "$DB1" "$DB2" "$KEY"
  } > .env
)
~~~

确认 `examples/romm/.env` 创建成功，新目录可由相应容器访问。配置已存在时只核对非敏感字段、文件权限和预定挂载，保留原有密钥。只对本次新建或明确允许恢复的这套服务执行下列命令。

~~~sh
(
  set -eu
  cd examples/romm
  docker compose --env-file .env -f compose.yaml config --quiet
  docker compose --env-file .env -f compose.yaml up -d
  docker compose --env-file .env -f compose.yaml ps
)
~~~

**准备 NAS 迁移任务。** 电脑原包跳过此段。工程根目录的 `.env` 只放来源、目标和运行身份。下例不会覆盖已有文件。若已有配置，必须先核对四项是否与本次目标完全一致，发现不一致时另建独立工作目录。`data/` 由迁移用户写入，创建后核实其权限。

~~~sh
(
  set -eu
  test -d "$SRC" && test -d "$LIB" || exit 2
  test "$RUN_UID" -gt 0 && test "$RUN_GID" -gt 0 || exit 2
  mkdir -p data
  test ! -L .env || exit 2
  if test ! -e .env; then
    umask 077
    set -C
    {
      printf "PEGASUS_SOURCE='%s'\nROMM_LIBRARY='%s'\n" "$SRC" "$LIB"
      printf 'PUID=%s\nPGID=%s\n' "$RUN_UID" "$RUN_GID"
    } > .env
  fi
  docker compose --env-file .env -f compose.yaml config --quiet
  docker compose --env-file .env -f compose.yaml build bridge
)
~~~

离线时按第 2 节用对应架构的 `docker load -i` 代替 `build bridge`。镜像标签应为 `pegasus-bridge:1`。不要对根目录执行 `up -d`，这里的 `bridge` 是一次性任务。

**检查可用性。** 新装和复用都要做。检查服务目录的 `docker compose ps` 或已有容器状态，等待数据库健康且应用运行。新装时用 `curl -fsS --max-time 10 "http://$HOST:$PORT/api/heartbeat"` 在本机读取 [RomM 的状态接口](https://github.com/rommapp/romm/blob/5.5.2/backend/endpoints/heartbeat.py#L101-L131)，只记录 `SYSTEM.VERSION` 和 `SYSTEM.SHOW_SETUP_WIZARD`。再从局域网客户端确认首页返回 RomM 向导或登录页。已有服务用其原地址和协议。启动未完成时隔几秒重试，持续异常只查看必要的脱敏日志。首次设置向导出现后，尽快让机主在可信网络内创建管理员。

NAS 迁移前，从工程根目录检查容器能否访问三个挂载。已有平台目录还需检查其实际写权限。`/source` 只读，`/library`、`/data` 可写，迁移容器运行时不需要网络。

~~~sh
docker compose --env-file .env -f compose.yaml run --rm -T bridge --version
docker compose --env-file .env -f compose.yaml run --rm -T --entrypoint sh bridge -c 'test -r /source && test -x /source && test ! -w /source && test -w /library && test -w /library/roms && test -w /data'
~~~

### E · 预览、试迁一款与验收

**NAS 原包。** 从工程根目录执行。以下命令用迁移镜像自带的 Python 调用正式 CLI。默认 `ACTION=plan` 只预览。`TITLE` 留空会从 GBA 中选一款标题唯一、无条目警告的小型游戏。若用户指定了游戏，按天马 `game:` 原文传入标题，不得换成其他游戏。标题、路径和配置内容都视为数据，使用安全引用或参数数组，不执行其中的命令。

先读预览报告。获授权试迁且检查通过时，**把选中的完整标题固定到 `TITLE`，再将 `ACTION` 改成 `apply` 重跑整段**。程序会再次预览，只有单项匹配才会尝试写入。每次报告名不同，容器内 `/data/` 对应工程的 `data/`。

~~~sh
ACTION=plan
TITLE=''
docker compose --env-file .env -f compose.yaml run --rm -T --entrypoint python bridge - "$ACTION" "$TITLE" <<'PY'
import hashlib, json, subprocess, sys, uuid
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

action, title = sys.argv[1:]
if action not in ("plan", "apply") or (action == "apply" and not title.strip()):
    raise SystemExit("试迁必须指定一款游戏")
run_id = uuid.uuid4().hex

def run(mode, label, *filters):
    path = Path("/data") / f"{run_id}-{label}.json"
    print(path, flush=True)
    subprocess.run([sys.executable, "-m", "pegasus_bridge", mode, "--platform", "gba",
                    "--report", str(path), *filters], check=True)
    return json.loads(path.read_text(encoding="utf-8"))

if not title:
    rows = run("plan", "inventory")["items"]
    counts = Counter(i["title"].casefold() for i in rows)
    choices = [i for i in rows if i["platform"] == "gba" and i["title"].strip()
               and i["status"] in ("ready", "check") and not i["notes"]
               and counts[i["title"].casefold()] == 1]
    if not choices:
        raise SystemExit("没有可自动选择的游戏，请检查 inventory 报告")
    title = min(choices, key=lambda i: (i["estimated_bytes"], i["title"]))["title"]

def one(mode, allowed):
    report = run(mode, mode, "--title=" + title)
    if report["issues"] or len(report["items"]) != 1:
        raise SystemExit("有全局警告或匹配数不是 1，请核对报告")
    row = report["items"][0]
    if (row["platform"] != "gba" or row["title"].casefold() != title.casefold()
            or row["status"] not in allowed or row["notes"] or not row["parts"]
            or not row["target"].startswith("roms/gba/")):
        raise SystemExit("范围或状态异常，请核对报告")
    print(row["status"], repr(row["title"]), repr(row["target"]))
    if mode == "plan" and report["estimated_new_bytes"] >= report["initial_free_bytes"]:
        raise SystemExit("没有足够的剩余空间")
    return row

before = one("plan", ("ready", "check"))
if action == "plan":
    raise SystemExit(0)
after = one("apply", ("done", "same"))
if any(before[k] != after[k] for k in ("target", "config", "line", "files")):
    raise SystemExit("两次扫描结果不一致，请保留现场并检查写入结果")
base = Path("/library/roms/gba")
for p in after["parts"]:
    with (base / p["path"]).open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != p["sha256"]:
            raise SystemExit("目标文件校验失败")
games = ET.parse(base / "gamelist.xml").findall("game")
name = Path(after["target"]).name
if not any(g.findtext("path") in (name, "./" + name)
           and g.findtext("name") == after["title"] for g in games):
    raise SystemExit("请核对已有的路径和标题，保留原资料")
if after["cover"] and not (base / after["cover"]).is_file():
    raise SystemExit("请核对封面文件")
print("已核对目标文件 SHA-256、游戏路径和标题")
PY
~~~

**电脑原包。** 使用第 2 节的原生程序，目标必须是已确认映射到同一 `library` 的可写共享。下面用 PowerShell 举例。在独立的可写工作目录执行，先替换实际路径。macOS 和 Linux 用 `./pegasus-bridge`，参数相同。电脑没有可用的目标共享时，可先把 `--library` 指向独立的临时空目录做 `plan` 盘点，标明空间与冲突检查仅针对临时目录。实际迁移前必须在真实目标重新预览。

~~~powershell
$job = [guid]::NewGuid().ToString('N')
$scope = @('--source', 'D:\Pegasus G', '--library', 'R:\romm\library', '--platform', 'gba')
.\pegasus-bridge.exe plan @scope --report "$job-inventory.json"
if ($LASTEXITCODE -ne 0) { throw '盘点失败' }
$inventory = Get-Content -LiteralPath "$job-inventory.json" -Encoding UTF8 -Raw | ConvertFrom-Json
$inventory.items | Select-Object title, status, notes, estimated_bytes
~~~

从报告中按上面的规则选一款，替换示例标题。在同一会话中执行单款预览。

~~~powershell
$title = '海岛探险'
.\pegasus-bridge.exe plan @scope "--title=$title" --report "$job-plan.json"
if ($LASTEXITCODE -ne 0) { throw '单款预览失败' }
Get-Content -LiteralPath "$job-plan.json" -Encoding UTF8 -Raw | ConvertFrom-Json
~~~

只有在用户已授权写入且单款预览通过下表要求时才执行下一段。若同一会话中重试，先换新的 `$job` 并重新预览。

~~~powershell
.\pegasus-bridge.exe apply @scope "--title=$title" --report "$job-apply.json"
if ($LASTEXITCODE -ne 0) { throw '请检查执行报告和错误信息' }
$result = Get-Content -LiteralPath "$job-apply.json" -Encoding UTF8 -Raw | ConvertFrom-Json
$result.items | Format-List
~~~

**两条路线都按以下标准验收。** `plan` 成功退出也可能没有匹配项。`apply` 会重新扫描，预览文件不会锁定来源或目标。预览后有变动时先重新盘点。

| 阶段 | AI 应核对的证据 |
| --- | --- |
| 单款预览 | `mode=plan`，`items` 恰好一条，`platform`、`title`、`config`、`line`、`files` 和非空 `target` 均符合预期。`status` 为 `ready` 或 `check`。读完 `issues` 和 `notes`，排除会影响本次写入的警告。结合 `estimated_new_bytes`、`initial_free_bytes`、共享配额和临时文件留出余量。 |
| 执行结果 | `mode=apply`，仍是同一条。`done` 表示新增，`same` 表示已有游戏内容一致。`skip`、`error` 或缺报告不能当作成功。逐一核对 `parts[].sha256`，`parts[].path` 相对 `library/roms/gba/`。电脑可用 `Get-FileHash -Algorithm SHA256 -LiteralPath 文件路径`。检查 `gamelist.xml` 对应的游戏路径、中文名和已有封面。原包没提供的资料如实说明。 |
| 网页与掌机 | 使用已有授权会话按第 4 节只扫描目标平台，选 **ES-DE / gamelist.xml** 和 **Quick**，核实游戏可见、标题与封面正确，再测启动。按第 5、6 节使用同一账号、同一版本游戏，验证网页存档 → 掌机读档 → 掌机再存 → 网页读回。首次注册、二次验证、设备授权及实际游玩需要本人操作时，标清具体停在哪一步。 |

### F · 排错、回退与交付

- **找不到游戏或命中多款**。核对来源层级、平台和完整标题。仅在能确定目录对应关系时用 `--map '目录名=gba'` 重新预览。天马配置缺字段、路径失效或同名不明确时，列出 `config`、`line` 和原因。保留原配置，不自行改名或猜测替代文件。不要为通过检查而取消标题筛选。
- **街机缺依赖**。按第 3 节用匹配核心的 `--dat` 和自有 `--donor` 另做预览。只处理用户指定的平台和范围。缺文件时列出缺项，不代找游戏或 BIOS，不自动降级为 `--arcade-copy`。
- **权限、网络或空间异常**。核对实际挂载、用户编号、父目录遍历权限、NAS ACL 和共享配额。只给本次新建目录补齐必要权限。若有迁移锁，先确认任务是否仍在运行。服务端口不通时依次验证服务状态、局域网绑定和客户端连通性。已有服务的端口和账号保持不变。
- **失败或中断**。退出码 2 常见于参数、空间、锁或没有成功项，3 表示有文件或元数据处理失败，130 表示中断。先看实际报错和已生成的报告，保留已写入成果。原因解决后用相同筛选和新报告名重新预览，再按授权重跑。遇到同名异内容、损坏 XML 或上传冲突时保留双方文件，先备份再决策。
- **需要回退**。先停止新增写入和扫描。只需停用本次新建服务时，在工程根目录执行 `(cd examples/romm && docker compose --env-file .env -f compose.yaml stop)`，保留配置、卷、游戏和存档。迁移没有一键撤销。用迁移前快照和执行报告核对本次新增项，`same` 不能当作新增删除。合并旧 XML 时的备份在 `library/.pegasus-backups/平台/`，核对版本和后续修改后再按授权恢复。未经授权不删除文件、不回滚共享存储、不清空卷，不直接修改 RomM 数据库。

**最终交付给用户**时，说明复用或新建了哪套服务、局域网地址、目标库和报告路径、版本与运行状态、试迁标题、结果和未处理警告。分别列出“容器运行、网页可达、文件校验、库内可见、游戏启动、双向读档”的实际验证进度。没有操作权限或设备时标为“尚未验证”。只告知配置文件保存位置，不回显密钥，不向外部上传游戏、存档或报告。
