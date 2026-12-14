# 让掌机只下载一款街机也能找到共享芯片

同一批文件在天马 G 里能玩，单独下载一个 ZIP 后却报缺件，常见原因是游戏还用了父集、设备或 BIOS 里的文件。Pegasus Bridge 可以按目标核心的清单，尝试把这款游戏需要的芯片装进一个新 ZIP。原包保持不变。有关父集、克隆版和 Full Non-Merged 的区别，参见 [Libretro 街机指南](https://docs.libretro.com/guides/arcade-getting-started/)。

## 先确定掌机用哪个核心

| 目标 | 准备工作 |
| --- | --- |
| FBNeo | 取与所用核心版本相符的 [Arcade only XML DAT](https://github.com/libretro/FBNeo/blob/master/dats/FinalBurn%20Neo%20%28ClrMame%20Pro%20XML%2C%20Arcade%20only%29.dat)。仓库默认分支会更新，用旧核心时请核对版本。 |
| MAME | 用对应版本的 MAME 执行 `mame -listxml > mame.xml`，导出完整机器和设备表。参见 [MAME 命令说明](https://docs.mamedev.org/commandline/commandline-all.html#frontend-verbs)。 |

网页端和掌机端的核心可能不同。先在最常用的设备上试一款，再测试另一端。同名驱动也可能因版本差异要求不同的芯片。DAT 只提供核对信息，全部数据都从你指定的本地文件中读取。

## 先预览，再复制

下面以容器可见路径为例。把天马 G 只读挂到 `/source`，把 RomM 的游戏库挂到可写的 `/library`。另建一个可写的 `/data` 目录来存放 DAT 和报告。桌面端直接换成对应本机路径。

```sh
pegasus-bridge plan --source /source --library /library --platform fbneo --dat /data/fbneo.dat --donor /source/RetroArch/system/fbneo --report /data/fbneo-plan.json
```

按实际目录大小写替换路径。如果另有散放的父集或 BIOS 包，可再次追加 `--donor /source/more`。只选包含街机 ZIP 的目录，工具会递归读取 ZIP 目录表。让几个 TB 的整个 NAS 参与索引会拖慢扫描。

核对报告中的游戏名、补件数、缺件和估算空间。如果没有未解决的冲突，将 `plan` 改为 `apply`。每次运行用一个新的报告文件名。

```sh
pegasus-bridge apply --source /source --library /library --platform fbneo --dat /data/fbneo.dat --donor /source/RetroArch/system/fbneo --report /data/fbneo-apply.json
```

MAME 单独运行一轮，把平台改成 `mame`，清单改成 `/data/mame.xml`，共享库换成自己的 MAME 目录。每次只指定一种核心的 DAT。已有经过验证的独立 ZIP 时，可改用 `--arcade-copy` 原样复制，并去掉 `--dat` 与补件目录参数。原样复制不会检查或补齐依赖。

## 工具会做哪些检查

1. 对照 ZIP 文件名和 DAT 里的驱动短名。例如示例驱动 `mini` 要用 `mini.zip`。输出保留短名，中文标题交给 RomM 展示。
2. 读取该驱动需要的芯片表，沿父集查找 BIOS，并处理声明的设备依赖。克隆版只取自身清单要求的父集芯片，避免把原版程序覆盖到改版。MAME 优先采用默认 BIOS 选项。
3. 按字节数和 CRC 查找芯片。优先使用本包数据，再从本地索引里补齐。预览只核对目录表，按未压缩体积加余量估算空间。正式写入时流式校验实际数据，DAT 给出 SHA-1 时一并比对。
4. 跳过 `nodump` 和缺失的可选芯片。部分 FBNeo DAT 漏标 PGM 的可选 PAL。仅针对 FBNeo 中名称为 `pal.u7`、长度 279 字节、CRC 为 `bfa23d78` 的条目，采用 [FBNeo 驱动源码](https://github.com/finalburnneo/FBNeo/blob/master/src/burn/drv/pgm/d_pgm.cpp) 的可选标记。
5. 合并包只输出所选驱动清单中的芯片。当前版本看不懂的根目录芯片或同名子目录里的陌生芯片会触发警告，以免把改版悄悄换成原版。独立改版如果在 DAT 中有自身驱动且内容匹配，可以处理。

## 怎么看警告

| 现象 | 接下来做什么 |
| --- | --- |
| 缺少必需芯片 | 按报告里的文件名、长度、CRC，检查自己的父集、BIOS 和共享目录。补充目录后重跑预览。 |
| 源芯片与 DAT 不符 | 核对版本与改版来源。保留原 ZIP 和配置，先在目标核心单独测试。 |
| 缺少设备或父集定义 | 使用完整 XML 导出，避免只导出单一游戏的记录。 |
| ZIP 损坏、同名成员冲突、加密、链接或路径异常 | 从自己的备份恢复后重试。对天马配置只报告问题，不会自动改写。 |
| 报 CHD 依赖或音频采样 | 工具跳过需要额外 CHD 的游戏。独立采样音频需另行处理。 |
| 显示 `Romset is unknown` | 核对 ZIP 短名和该端核心是否收录这个驱动。补件无法给旧核心添加驱动。 |

目前自动重建只支持 ZIP 中的普通存储或 Deflate 成员。单个输入 ZIP 上限 4 GiB、16,384 项，展开合计 8 GiB，单芯片 512 MiB。每款输出的未压缩数据上限 2 GiB、4,096 个芯片。7z、补丁合成和需要手工判断的改版不在自动重建范围内。

**最后做一次脱离源包的验证。** 在 RomM 扫描后，让 Argosy 只下载这一款，确认能进入游戏、投币和操作，再试网页端。ZIP 校验通过仅说明文件与清单相符。
