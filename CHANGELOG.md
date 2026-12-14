## Pegasus Bridge v1.0.1 · 从天马 G 到 RomM

把天马 G 的游戏、中文资料与封面迁入 RomM，在网页和安卓掌机之间同步进度。先用一款游戏试迁，保留天马原包。

- **自己部署**可以查看[图文教程](https://github.com/vincywindy/pegasus-bridge/blob/v1.0.1/docs/guide.md)，或下载离线 `Pegasus-Bridge-Guide.html`，内含真实界面截图和两份可展开的示例报告。
- **交给 AI 部署**可以发送[原始 Markdown](https://raw.githubusercontent.com/vincywindy/pegasus-bridge/v1.0.1/docs/guide.md) 或附件 `Pegasus-Bridge-Guide.md`。根目录的 `deploy.py` 默认只读检查，支持在 NAS 新装 RomM 或核对既有容器，不自动复制游戏。
- **桌面与 NAS**提供 Windows x64、macOS Intel 和 Apple Silicon、Linux x64 和 ARM64 程序包。Docker 离线镜像为迁移工具，配套 Compose 和配置模板在源码与原生包内。
- **街机**可按匹配模拟器核心的 XML DAT 从本地文件尝试补齐依赖。天马配置有误时警告并保留来源文件。

请按 `SHA256SUMS` 校验下载的文件。原生程序未做商业签名。迁移前请备份已有游戏库和存档。
