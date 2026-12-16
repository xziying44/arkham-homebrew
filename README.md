# 🎴 阿卡姆印牌姬

---

<p align="center">
  <img src="https://img.shields.io/badge/release-v3.2-orange" alt="release v3.2" />
  <a href="https://github.com/xziying44/arkham-homebrew/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/license-MIT-green" alt="license: MIT" />
  </a>
  <img src="https://img.shields.io/badge/python-3.11%2B-blue?logo=python" alt="python 3.11+" />
  <img src="https://img.shields.io/badge/vue-3.x-42b883?logo=vue.js" alt="vue 3" />
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS-informational" alt="Platform: Windows | macOS" />
</p>

<p align="center">
  <strong>简体中文</strong> |
  <a href="./README_en.md">English</a>
</p>

**阿卡姆恐怖 LCG 自定义制卡工具**

一款专为《阿卡姆恐怖：卡牌版》设计的可视化制卡工具，让您轻松创建、编辑和导出自定义卡牌，打造属于自己的恐怖冒险故事。

---

## ✨ 核心特性

### 📝 可视化卡牌编辑器

- **20+ 种卡牌类型支持**：调查员、技能、支援、事件、弱点、地点、密谋、剧本、敌人等
- **所见即所得编辑**：实时预览卡牌效果，直观调整设计
- **智能表单系统**：根据卡牌类型自动显示相关字段，简化编辑流程

### 🌐 双语支持

- [第二季基础游戏重制、扫描图校准与默认排版对照](docs/core-2026-reconstruction.md)

- **界面语言**：中文/英文界面随意切换
- **字体系统**：自动适配中英文字体，支持混排
- **富文本渲染**：支持 HTML 风格标签（粗体、斜体、图标、换行等）

### 🎨 高级排版控制

- **插画变换编辑**：精确调整图片的缩放、裁剪、旋转、位移和翻转
- **文字边界编辑**：自定义文本区域位置和大小，实现复杂排版
- **模板系统**：305+ 精美卡牌模板，覆盖全系列卡牌类型

### 📦 内容包管理

- **项目组织**：基于工作区的文件管理，支持大型项目
- **遭遇组系统**：轻松管理剧本/战役中的卡组结构
- **批量操作**：支持内容包级别的批量导出和编号

### 🎲 多格式导出

- **图片导出**：PNG/JPG 格式，支持自定义 DPI 和出血
- **PDF 导出**：适合打印的拼版 PDF，支持 A4/Letter 等规格
- **TTS 导出**：一键生成 Tabletop Simulator 脚本和对象
- **ArkhamDB 导出**：导出为 ArkhamDB 格式，方便分享

### 🚀 专业功能

- **AI 出血处理**：使用 LaMa 或镜像算法自动生成出血区域
- **GitHub 图床**：集成图床功能，快速分享卡牌图片
- **牌组构建器**：支持复杂的 DeckOption 系统，构建可选牌组
- **升级卡系统**：调查员升级卡与 Power Word 脚本支持

---

## 📥 安装与启动

### Windows 系统

1. **下载应用**
   访问 [GitHub Releases](https://github.com/xziying44/arkham-homebrew/releases) 页面，下载最新版本的 `arkham-homebrew-windows-x64.zip`
2. **解压文件**
   将 ZIP 文件解压到任意目录（建议路径不包含中文）
3. **运行程序**
   双击 `Arkham Card Maker.exe` 启动应用

**目录结构说明（Windows 发行版示例）**：

```text
Arkham Card Maker/
├── Arkham Card Maker.exe   # 主程序（双击启动）
├── _internal/              # 运行时依赖与资源
│   ├── fonts/              # 字体资源
│   ├── images/             # 模板与美术资源
│   ├── templates/          # TTS 脚本等模板
│   └── ...                 # 其他内部依赖
├── logs/                   # 运行日志
├── global_config.json      # 全局配置
└── recent_directories.json # 最近使用的工作区记录
```

### macOS 系统

1. **下载应用**
   访问 [GitHub Releases](https://github.com/xziying44/arkham-homebrew/releases) 页面，根据您的 Mac 芯片类型下载：

   - **Apple Silicon（M1/M2/M3）**：下载 `Arkham-Card-Maker-macOS-arm64.dmg`
   - **Intel 芯片**：下载 `Arkham-Card-Maker-macOS-x86_64.dmg`
2. **安装应用**

   - 双击 `.dmg` 文件打开安装器
   - 将 "Arkham Card Maker" 拖入 "Applications" 文件夹
3. **首次运行**

   - 打开 "应用程序" 文件夹，找到 "Arkham Card Maker"
   - 右键点击，选择 "打开"（首次需要授权运行未签名应用）
   - 在弹出的安全提示中点击 "打开"

---

## 🐳 Docker Compose（Linux 本地部署）

适合在 Linux 上以服务方式运行，无需在本机安装 Python/Node 依赖。

```bash
# 1) 准备持久化目录：workspace 为卡牌工作区，data 保存配置与日志
mkdir -p workspace data

# 2) 构建并启动（首次构建需下载依赖）
docker compose up -d --build

# 3) 浏览器打开
#    http://127.0.0.1:5000
```

启动时容器会自动打开 `/workspace`，在首页“最近项目”中点击 `workspace` 即可进入编辑器（容器内没有桌面环境，无法弹出系统目录选择框）。

常用参数：

| 需求             | 命令/变量                                                     |
| ---------------- | ------------------------------------------------------------- |
| 使用已有卡牌目录 | `ARKHAM_WORKSPACE_DIR=/home/you/cards docker compose up -d` |
| 允许局域网访问   | `ARKHAM_BIND=0.0.0.0 docker compose up -d`                  |
| 查看日志         | `docker compose logs -f app`                                |
| 停止服务         | `docker compose down`                                       |
| 数据持久化       | `./data`（配置/日志）与 `./workspace`（卡牌）             |

说明：当前 compose 使用 `network_mode: host`（本机 Docker bridge 的 veth 受限）；若你的 Docker 网络正常，可改为 `ports: ["5000:5000"]` 并移除 host 网络配置。

---

### Tabletop Simulator 收藏目录

桌面版会查找系统文档目录或本机已有的 TTS 收藏目录。若使用自定义路径，可将环境变量 `ARKHAM_TTS_SAVED_OBJECTS` 指向 `Saved Objects` 目录，导出文件写入其下的「阿卡姆姬制作」。Docker 用户可将宿主机的收藏目录以可写方式挂载到容器并将该变量设为容器内对应路径。未挂载时，内容包仍会在工作区内导出 JSON。

选择 Steam 模式时，制卡器提供本地图片链接。保持服务运行，载入物品后在 TTS 的 Steam 云存储管理中上传资源，完成后重新保存物品。跨设备分享前请确认图片地址已替换为 Steam 云链接。

## 🚀 快速入门

### 第一步：选择工作区

首次启动后，您需要选择或创建一个工作区目录用于存储卡牌文件：

1. 点击 **"选择工作目录"** 按钮
2. 选择一个空目录或新建文件夹（建议为每个项目创建独立目录）
3. 应用会自动加载工作区文件树

### 第二步：创建第一张卡牌

1. **新建卡牌文件**
   在左侧文件树中右键点击目录，选择 **"新建文件"**，输入文件名（如 `my-card.card`）
2. **选择卡牌类型**
   在编辑面板中，从 **"卡牌类型"** 下拉菜单选择类型（如"技能"、"支援"等）
3. **填写卡牌信息**
   根据表单提示填写卡牌字段：

   - **基础信息**：卡牌名称、副标题、特质等
   - **数值属性**：费用、技能图标、生命/理智等
   - **文本内容**：卡牌描述、规则文本、引用文字等
   - **插画设置**：上传或选择插画图片
4. **实时预览**
   右侧预览面板会实时显示卡牌效果，调整满意后点击 **"保存"**

### 梦境费用

在事件卡或支援卡的「数值属性 → 卡牌费用」转盘中选「梦境」，左上角会显示银灰色球体并保留等级点。梦境值写在正文开头，例如「梦境 2。」或「Dreaming 2.」。切换费用不改写正文。卡牌与 arkham.build 数据都用 `cost: -5` 表示梦境。

### 调查员的可选卡牌

在调查员编辑器中打开「牌库选项 → 可选卡牌」。程序优先读取工作区根目录的 `cards.json`，其次读取本机配置目录的同名文件（Docker 部署为 `data/cards.json`）。也可以临时导入文件，点击「重新读取」恢复默认来源。支持卡牌数组、`cards`、`data.cards` 和 `data.all_card`。卡表需包含编号、名称、卡牌类型和等级，例如 `code`、`name`、`type_code`、`xp`。

列表按从上到下首次命中的规则归类。点击排除条件可检查被排除的卡牌。选择分支前显示各分支的并集。展开卡牌可查看原文，并通过编号打开 arkham.build。试算支持常用 BuildQL 比较、正则和逻辑组合，完整牌组仍需核对数量上下限、签名卡和禁忌表。

职阶、技能和混乱标记的中文显示名依据《阿卡姆魔典》1.0 第 47 页。旧卡牌的内部字段和图标标签仍可使用。「快速」位于关键词菜单，闪电图标表示免费触发。卡牌标签位于「TTS 选项」内。

### 遭遇组和底部图标

在「插画与素材 → 遭遇组」或「卡牌信息 → 底部图标」打开 **图标设置**，选择已有 PNG、SVG 或导入新的 SVG。拖动图标或填写水平、垂直偏移，调整缩放后点击「保存并使用」。图标设置立即生效。更改卡牌引用后仍需保存卡牌，更改工作区默认底标后需保存设置。

- 遭遇组文件存放在工作区设置指定的目录，底部图标存放在工作区根目录。导入支持 2 MB 以内的 UTF-8 纯矢量 SVG，请先将文字转为路径并移除脚本、滤镜及嵌入图片。
- 缩放和偏移按工作区相对路径记录在 `.icon-layouts.json`。偏移相对于各卡型的默认图标槽，向右、向下为正值。同一文件在所有卡牌中共享设置，改名或移动后需重新设置。迁移工作区时请一并复制此隐藏文件。
- 同一遭遇组目录中，已有同名 PNG 优先。导入时不会覆盖其他图标。图标调整后再次增量导出，会更新引用它的卡图。

### 第三步：高级编辑（可选）

如果需要更精细的排版控制：

- **插画布局编辑**：点击 **"插画布局"** 标签页，调整图片的缩放、裁剪、旋转等参数
- **文字边界编辑**：点击 **"文字边界"** 标签页，自定义文本区域的位置和大小

### 第四步：导出卡牌

完成编辑后，您可以导出为多种格式：

1. **单卡导出**

   - 点击卡牌编辑器右上角的 **"导出"** 按钮
   - 选择格式（PNG/JPG）、规格（标准/Poker/Tarot 等）和出血选项
   - 点击确认，图片将保存到工作区对应目录
2. **批量导出**

   - 切换到 **"TTS 导出"** 页面
   - 选择内容包或遭遇组
   - 点击 **"导出 TTS"** 或 **"导出 PNP PDF"**，批量生成所有卡牌

---

## 📖 更多资源

- **用户指南**：[完整用户手册](docs/user-guide-zh.md)（详细功能说明与高级用法）
- **arkham.build / ArkhamHorror 工作流**：[自定义卡牌端到端工作流](docs/arkhambuild-workflow.md)（卡牌 code 约定与导出/导入步骤）
- **GitHub 仓库**：[https://github.com/xziying44/arkham-homebrew](https://github.com/xziying44/arkham-homebrew)
- **问题反馈**：[提交 Issue](https://github.com/xziying44/arkham-homebrew/issues)
- **更新日志**：[查看 Releases](https://github.com/xziying44/arkham-homebrew/releases)

---

## 🤝 贡献与反馈

如果您在使用过程中遇到问题或有改进建议，欢迎通过以下方式参与：

- 在 GitHub 提交 [Issue](https://github.com/xziying44/arkham-homebrew/issues)
- 发送邮件至项目维护者
- 参与讨论和功能建议

---

## 📄 许可证

本项目采用 MIT 许可证开源。详见 [LICENSE](LICENSE) 文件。

---

**感谢您使用阿卡姆印牌姬！祝您创作愉快！** 🎉

- [从外语卡图导入、设置本地模型或云端 API 并翻译卡牌](docs/工作区卡图导入与AI翻译.md)
