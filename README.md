# 阿卡姆印牌姬 · 卡牌设计工坊

[原作者 小小银同学](https://github.com/xziying44/arkham-homebrew) · [本分支](https://github.com/zihunyeyu/arkham-homebrew-fork/tree/feature/card-studio) · [English](README_en.md) · [Русский](README_ru.md) · [MIT 许可](LICENSE)

为《诡镇奇谈：卡牌版》制作自定义卡牌。从一张调查员的正反面开始，给同一份原稿添加译文，再把调查员和签名卡编入内容包，导出供打印、Tabletop Simulator 或 arkham.build 使用的文件。

这里是基于 **小小银同学** 的 [arkham-homebrew](https://github.com/xziying44/arkham-homebrew) 继续开发的 `feature/card-studio` 分支。工作区、第二季制卡、多语言和内容包流程均有改动。要使用下图中的功能，请按[本分支启动方式](#启动本分支)运行。上游发行版和其他语言的旧版说明可能与本页有差异。

![深色工作区中并排预览调查员正反面，下方编辑基础信息](docs/screenshots/studio-workspace.jpg)

[快速启动](#启动本分支) · [制作第一张卡](#制作第一张卡) · [多语言对照](#给同一张卡添加译文) · [内容包与导出](#编排和导出内容包) · [文档与版权](#文档与版权)

## 启动本分支

### Linux 与 Docker Compose

仓库包含构建好的前端。首次运行需要联网构建镜像。

```sh
git clone --branch feature/card-studio --single-branch https://github.com/zihunyeyu/arkham-homebrew-fork.git
cd arkham-homebrew-fork
mkdir -p workspace data
docker compose up -d --build
```

打开 [本机制卡器](http://127.0.0.1:5000)，在「最近项目」中选择 **workspace**。容器内无法弹出宿主机的文件夹窗口。如果已有卡牌，启动前在仓库根目录的 `.env` 里设置 `ARKHAM_WORKSPACE_DIR=/你的卡牌目录`，再运行上面的 Compose 命令。

| 需要做什么 | 操作 |
| --- | --- |
| 备份或迁移 | 复制整个卡牌目录，包含隐藏文件。默认目录为 `workspace/`。另行保管 `data/` 中的配置和密钥 |
| 检查启动状态 | `docker compose ps` 或 `docker compose logs -f app` |
| 更新本分支 | 保存正在编辑的卡牌，在干净的分支上执行 `git pull --ff-only`，再执行 `docker compose up -d --build` |
| 停止服务 | `docker compose down` |

默认使用主机网络，仅监听 `127.0.0.1:5000`。在可信局域网内可以设置 `ARKHAM_BIND=0.0.0.0`。服务可读写工作区，请勿直接暴露到公网。使用 Python 启动、修改 Vue 前端或在云端开发时，参阅[开发与私有端口转发](CLOUD.md)。

<details>
<summary>Windows 和 macOS 用户下载上游桌面版</summary>

从[原作者的 Releases](https://github.com/xziying44/arkham-homebrew/releases) 下载与系统对应的文件，具体文件名以发行页为准。

- Windows x64 用户可解压 `arkham-homebrew-windows-x64.zip`，保留同目录下的 `_internal` 资源，双击 `Arkham Card Maker.exe`。遇到路径问题可尝试纯英文目录。
- macOS 用户按 Apple Silicon 或 Intel 选择 arm64 或 x86_64 的 DMG，打开后把应用拖入「应用程序」。首次打开未签名应用前请确认下载来源。
- 桌面版可以从首页选择已有卡牌文件夹，也可以用空文件夹开始新项目。

</details>

## 制作第一张卡

1. 在左侧文件资源管理器点 **＋ → 从模板创建**。选择第一季或第二季，再选卡型、职阶，填写卡名并点击「创建并编辑」。也可以直接新建空白卡牌。
2. 在 **基础信息** 填写特性、费用、等级或调查员属性。投入图标可以像文字一样插入、移动光标和删除。选中预览上方的正面或反面即可切换编辑对象。
3. 在 **文本内容** 切换效果、风味或构筑文本。点击「图标」浏览符号，输入 `/et` 查找古神图标。要保留斜杠，输入 `/` 后按空格退出菜单。用「高级文本布局」调整文字边界。
4. 在 **插画与素材** 设置裁剪、缩放、位置和旋转。预览区可以切换左右或上下布局。上下布局中，正面在左，背面在右。
5. 按 **Ctrl+S** 保存 `.card`。要给下一张卡复用设置，选「保存为模板」，之后可在「我的模板」中编辑或另存副本。

![卡牌模板库中选择第二季事件卡的职阶、编辑模板或创建卡牌](docs/screenshots/studio-templates.jpg)

### 三个常用的制卡细节

- **梦境费用**　在事件或支援卡的「基础信息 → 卡牌费用」里选择「梦境」。等级点保留，正文开头的「梦境 2。」需要自行填写。导出值为 `cost: -5`。
- **调查员牌库规则**　将 `cards.json` 放在工作区根目录，打开「牌库规则 → 可选卡牌」。程序也会查找配置目录下的同名文件，Docker 对应 `data/cards.json`。可以检查排除项并按编号跳转到 arkham.build。试算结果仍需结合数量限制、签名卡和禁忌表核对。
- **图标与术语**　闪电图标表示免费触发，「快速」在关键词菜单中。原有卡牌的内部字段和图标标签仍可使用。卡牌标签、备注与脚本集中在 **TTS** 页。

## 给同一张卡添加译文

首页或设置里的**界面语言**支持简体中文、繁体中文、英语、日语、俄语和波兰语。编辑器顶部的**多语言**用于翻译当前卡牌。两者独立，切换界面不会改写原稿。

选择目标语言后，对照原文填写卡名、特性、卡牌效果和风味文本。数值与插画共用，留空的字段沿用原文。「下一处待译」能定位遗漏的字段。下面是同一张调查员卡的英文预览。

![浅色工作区中对照中文原稿填写英文译文，左侧显示英文卡面](docs/screenshots/studio-translate.jpg)

如果手头只有其他语言的卡图，从 **＋ → 从其他语言卡图导入** 开始。识别后先核对匹配的卡牌、插画和文字，再保存为可编辑的原稿。OCR、图像修复与翻译各自有独立的依赖。手工编辑无需 API 密钥。

使用 AI 翻译前请查看[导入流程、模型配置、提示词和用量控制](docs/工作区卡图导入与AI翻译.md)。启用外部翻译服务时，待译文本会发往所选服务。密钥保存在本机配置目录中，请勿提交或随工作区分享。

## 编排和导出内容包

在 **内容包管理** 新建一个包，填写唯一的名称和可选的 `slug`（留空沿用包 ID），在「卡牌管理」添加卡牌。进入 **包内编排**，设置起始编号、份数、遭遇组和底部图标。点击「组合排序」预览结果，再应用排序并保存编排。编排写入当前内容包，同一张原稿可以在不同包中使用不同编号。

![组合排序与编号，左侧设置职阶、卡牌类型和等级的顺序，右侧预览编号](docs/screenshots/studio-packages.jpg)

同名文件不会被覆盖。在工作区重命名卡牌或文件夹会同步更新内容包引用。导出前请确认所有源卡都能读取，TTS 还需要每张卡的正反面图片地址。缺卡或缺面时导出会停止。

调查员和关联的签名卡优先。其他玩家卡可以按职阶、卡型、等级或文件创建时间组合排序。职阶排序将多职阶放在最后，卡型排序依次为支援、事件、技能和其他卡牌。

| 用途 | 入口和结果 |
| --- | --- |
| 单卡分享 | 编辑器底部「导出图片」可选 PNG 或 JPG，并设置尺寸与出血。需要水印时可选择 FFG 或自定义 SVG |
| 打印 | 内容包的「PNP导出」按纸张规格拼版生成 PDF |
| Tabletop Simulator | 「线上导出」生成 TTS 物品 JSON。联机前先确认图片可以从其他设备访问 |
| ArkhamDB | 导出独立的 `<名称>_arkhamdb.json` |
| arkham.build | 生成 `ContentPackage/<名称>_arkhambuild.json`，配图写入 `avif_cards/<slug>/`。后续导出复用未变更的记录和卡图，详见[编号、增量导出与导入](docs/arkhambuild-workflow.md) |

### 让其他玩家在 TTS 中看到卡图

选择 Steam 模式后，保持制卡器运行，先在 TTS 中载入物品，再通过 Steam 云存储管理上传资源，最后**重新保存物品**。分享前检查图片地址是否已替换为 Steam 云链接。其他玩家无法访问你电脑上的 localhost。

桌面版会查找系统文档或已有的 TTS 收藏目录。自定义目录可用 `ARKHAM_TTS_SAVED_OBJECTS` 指向 `Saved Objects`，物品写入其下的「阿卡姆姬制作」。使用 Docker 时需另外挂载可写目录，并在容器环境中设置对应路径。没有挂载时仍可从工作区取得 JSON。

<details>
<summary>SVG 图标、迁移和牌库数据格式</summary>

- 遭遇组文件存放在工作区设置指定的目录，底部图标存放在工作区根目录。导入支持 2 MB 以内的 UTF-8 纯矢量 SVG，请先将文字转为路径并移除脚本、滤镜及嵌入图片。
- 缩放和偏移按工作区相对路径记录在 `.icon-layouts.json`。偏移相对于各卡型的默认图标槽，向右、向下为正值。同一文件在所有卡牌中共享设置，改名或移动后需重新设置。迁移工作区时请一并复制此隐藏文件。
- 同一遭遇组目录中，已有同名 PNG 优先。导入时不会覆盖其他图标。图标调整后再次增量导出，会更新引用它的卡图。

在「可选卡牌」中也可以临时导入文件，点击「重新读取」恢复默认来源。支持卡牌数组、`cards`、`data.cards` 和 `data.all_card`。卡表需包含编号、名称、卡牌类型和等级，例如 `code`、`name`、`type_code`、`xp`。

</details>

## 文档与版权

- [中文用户手册](docs/user-guide-zh.md) · [English guide](docs/user-guide-en.md) · [日语字体与术语](docs/card-languages-ja.md)
- [第二季模板校准记录](docs/core-2026-reconstruction.md) · [小卡与遭遇组](docs/encounter-mini.md) · [更新日志](CHANGELOG.md)
- [原项目](https://github.com/xziying44/arkham-homebrew) · [上游发行记录](https://github.com/xziying44/arkham-homebrew/releases) · [上游问题反馈](https://github.com/xziying44/arkham-homebrew/issues)

遇到本分支独有的问题，请在[这个 fork](https://github.com/zihunyeyu/arkham-homebrew-fork) 提交修复或附上复现步骤。请注明分支、运行方式、卡型和语言，移除配置、密钥和私人工作区路径。确认在原版也能复现后，可向上游反馈。

**原作者 小小银同学（[xziying44](https://github.com/xziying44)）**

Copyright (c) 2025 小小银同学

感谢原作者及所有贡献者。项目代码沿用 [MIT License](LICENSE)，分发时请保留原版权声明和许可全文。此 fork 为社区项目，与 Fantasy Flight Games 无隶属关系。

《诡镇奇谈：卡牌版》的作品、插画与标志归相应权利人所有。截图中的「潮汐档案」为虚构示例，插画取自项目已有的 [Fantasy Flight Games 素材](https://www.fantasyflightgames.com/productline/arkham-horror-the-card-game/)。包标与遭遇组图标包含社区整理的矢量素材，来源见[资源声明](arkham-app/public/official-icons/NOTICE.txt)及[随附许可](arkham-app/public/official-icons/LICENSE.txt)。字体另见 [Noto CJK 字体许可](fonts/NotoCJK-OFL.txt)。
