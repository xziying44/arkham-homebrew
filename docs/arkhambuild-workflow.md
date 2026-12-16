# arkham-homebrew → arkham.build → ArkhamHorror 自定义卡牌工作流

本文件说明如何在三个本地项目之间打通"制作自定义卡牌 → 组建卡组 → 运行游戏"的完整闭环，重点是**卡牌 code 约定**与**导出/导入步骤**。

## 项目角色

| 项目 | 本地路径 | 角色 |
|---|---|---|
| arkham-homebrew | `/home/you/Projects/arkham-homebrew/` | 制作自定义卡牌，导出 arkham.build 内容包 JSON |
| arkham.build | `/home/you/Projects/arkham.build/` | 查看卡牌、按构筑规则组卡、导出卡组 |
| ArkhamHorror | `/home/you/Projects/ArkhamHorror/` | 运行卡牌游戏（内置 Homebrew 系统实现卡牌与效果） |

## 卡牌 code 约定（命门）

整条链路的唯一桥梁是**卡牌 code**，三处必须严格一致：

```
卡牌 code = ":<内容包 slug>:<3 位包内编号>"   例：:local-dev:001
```

- **前导冒号 + 中间冒号是 ArkhamHorror 的硬性格式**：前端 `cardImgPath`（`frontend/src/arkham/helpers.ts`）用正则 `/^:(.+):([^:]+)$/` 解析卡图路径 `homebrew/<slug>/cards/<NNN>.avif`，以及遭遇组/场景图标路径。**去掉冒号会导致卡图/遭遇组无法识别**。
- **slug**：内容包的稳定人类可读标识（如 `local-dev`、`tk001`），创建时固定、导出后不变。在 homebrew 的内容包「编辑元数据」里填写。
- **包内编号**：内容包内连续序号（零填充 3 位），由编号方案（`card_number`）决定。
- **build_code** 在「内容包管理 → 包内编排」中设置。保存后完整编号位于 `cards[].layout.build_code`。包内编号和 TTS 的 `script_id` 相互独立。

### 包内编排与预览

- 在「包内编排」中拖动卡牌或聚焦手柄后按上下方向键。拖动、组合排序和「按顺序编号」都会重新编号，手动指定的序号请在排序后填写。点击卡名可覆盖单张卡的版权、底部图标、遭遇组序号及 build_code。
- 「组合排序」先排所有调查员，每位调查员后紧跟其 TTS 配置里绑定的签名卡和关联的进阶、替换卡。共用的签名卡只编号一次。调查员小卡不占编号。
- 其他卡在各自遭遇组内默认按职阶、类型、等级从低到高排序。多职阶在职阶条件中排最后。类型按支援、事件、技能、其他排列。可调整优先级、增删条件或改用卡类优先，条件相同时保留原顺序。
- 「按创建时间」仍将调查员和签名卡置顶。文件系统没有创建时间时读取卡内 `created_at`，时间未知的卡排在同等条件末尾。
- 核对预览后点击「应用排序与编号」。保存编排会把排序条件存入当前包的 `meta.layout.sort`，再次打开可继续调整。
- 勾选多张卡，选择遭遇组并应用。组内序号按实际份数计算，例如两张卡各 3 份、1 份时显示 `1-3/4` 和 `4/4`。清空组内序号可恢复自动计算。
- 保存编排只更新当前 `.pack`。每张卡的覆盖值放在 `cards[].layout`，包默认值放在 `meta.layout`。未指定时继续读取旧 `.card` 的设置和工作区默认值。切换包或包内标签页会保存已修改的编排。
- 编辑器顶部可以切换单卡原稿与所属内容包。只有一个包时默认预览该包，多个包时默认预览原稿。保存卡牌不会写入预览所用的包内字段。
- 「TTS 选项」中的卡牌备注会接在物品描述的副标题下方，正反面相同的备注只显示一次。仅更新备注时可直接重新导出 TTS 文件。若修改了印在卡面上的编排，请先在「卡牌管理」重新生成本地图片或上传图片，TTS 使用包里已保存的图片地址。


对应关系：

| 层 | 字段 | 值 |
|---|---|---|
| homebrew 卡牌 | `build_code` | `:local-dev:001` |
| arkham.build 卡牌 | `code` | `:local-dev:001` |
| arkham.build 卡牌 | `pack_code` | `local-dev` |
| arkham.build 内容包 | `data.packs[].code` | `local-dev` |
| ArkhamHorror Homebrew 卡 | `CardDef` code | `:local-dev:001` |

> 说明：`meta.code`（内容包 UUID）与 slug 是两回事，导出时 `meta.code` 保持 UUID，仅 `pack_code`/卡牌 code 使用 slug。

## 步骤 1：homebrew 制作卡牌并导出

1. 在 homebrew 创建内容包，在「编辑元数据」里填写 **slug**（如 `local-dev`）；如需本地卡图，再填 **本地卡图 base URL**（如 `http://localhost:8080/img/arkham`）。
2. 制作卡牌（调查员、专属卡等）。卡牌表单「基本」页有 **build code** 字段，留空则导出时自动生成。
3. **构筑规则用结构化字段**（方案 A）：调查员卡在 **DeckOptionEditor（构筑选项编辑器）** 里填 `deck_options`（派系/等级/特性/数量），在 **TTS 脚本编辑器** 里填 `signatures`（专属卡）；不要只填卡背文本 `card_back.option/requirement`（那只是给卡背显示用，导出器不解析它）。
4. 应用卡牌编号（`card_number` 决定 `:slug:NNN` 里的 NNN）。
5. 在「内容包管理 → 线上导出」页点 **「导出 arkham.build 内容」**，得到 `ContentPackage/<名称>_arkhambuild.json`。

## 增量导出

- 先保存编辑中的卡牌和内容包。导出读取磁盘上的 `.card` 和 `.pack`。
- 首次生成完整的自定义内容文件 `ContentPackage/<名称>_arkhambuild.json`，普通 ArkhamDB 导出另存为 `<名称>_arkhamdb.json`。
- 后续导出会扫描当前包的源文件，按内容摘要识别变化。同一张卡的正面和独立背面记录一起更新，签名卡归属、定制卡绑定、平行调查员、重印和遭遇组的关联变化也会更新相关 JSON 记录。
- 卡牌数据保留在 `data.cards` 数组，按当前包顺序排列。记录有变化时先写临时文件再替换整个 JSON 文件。内容完全相同时，文件及 `date_updated` 保持不动。
- 勾选「只导出 JSON」后不更新卡图索引，下次导出卡图会补上遗漏的变化。更换渲染字体或全局素材后，如果要强制重新生成整包卡图，可先移走对应目录的 `.avif-index`。移走 JSON 同目录的 `.<文件名>.index` 会强制重新转换所有 JSON 记录。
- 从包中移除卡牌或调整编号后，导出器会清理本包索引中内容仍与生成时一致的旧卡图。不同包请使用不同 slug。旧版直接存放在 `avif_cards/` 根目录的文件不会被删除或移动。

## 本地卡图（无需图床）

- 自定义内容导出和 `POST /api/content-package/export-avif` 默认按 slug 写入 `avif_cards/<slug>/`。例如 `avif_cards/bangdream-avemujica/029.avif`、`029b.avif` 和 `029_thumbnail.avif`。默认卡背沿用官方图片。缺图或文件损坏时只重生成对应卡牌。
- 若显式填写了 ArkhamHorror 图源根目录，继续直接写入 `<root>/<slug>/img/cards/`。否则可把上述目录中的 AVIF 复制到 ArkhamHorror 的 `frontend/public/img/arkham/homebrew/<slug>/cards/` 下。
- 在内容包「编辑元数据」里填「本地卡图 base URL」= ArkhamHorror 的卡图服务前缀（如 `http://localhost:8080/img/arkham`），导出时就会自动给每张卡生成 `image_url = <base>/homebrew/<slug>/cards/<NNN>.avif`，arkham.build 直接显示本地卡图。
- 注意：arkham.build 不支持 `file://`/相对路径；本地卡图必须走 http(s)（本地 HTTP 服务器或 ArkhamHorror 的静态服务），或 data URI/图床。

导出的 JSON 结构（ArkhamDB 超集，arkham.build 可导入）：

```jsonc
{
  "meta": { "code": "<UUID>", "name": "...", "author": "...", "language": "zh", ... },
  "data": {
    "cards": [ { "code": ":local-dev:001", "name": "...", "type_code": "investigator",
                 "faction_code": "seeker", "pack_code": "local-dev", "position": 1,
                 "quantity": 1, "deck_options": [...], "deck_requirements": "...", ... } ],
    "encounter_sets": [],
    "packs": [ { "code": "local-dev", "name": "..." } ]
  }
}
```

## 步骤 2：arkham.build 导入与组卡

1. 打开 arkham.build → **Settings → Fan-made content → Import from file**，选择导出的 JSON。
2. 导入成功即显示「安装成功」，卡牌可在卡库中查看、按 `deck_options` 构筑规则组合法卡组（签名卡的 `deck_requirements`/`restrictions` 已支持冒号 code，专属卡自动纳入、限定调查员）。
3. 组好后用 **Export JSON** 导出卡组（`slots`/`sideSlots`/`investigator_code` 的 key 就是 `:slug:NNN`，与内容包 JSON 完全一致）。

## 步骤 3：ArkhamHorror 实现卡牌并导入卡组

arkham.build 导出的卡组能被 ArkhamHorror 识别的前提是：卡牌已作为**编译期内置 Homebrew** 实现，且 code 与 `build_code` 一致。

1. 在 ArkhamHorror 的 `backend/arkham-api/library/Arkham/Homebrew/<Name>/` 下新建（或复用）一个 Homebrew 包，code 用 `:<slug>:<NNN>`：
   - 调查员：`CardDefs/Investigators.hs` 里 `investigator ":local-dev:001" ...`，效果在 `Investigators/<Name>.hs`。
   - 玩家卡：`CardDefs/Assets.hs` 等里 `asset ":local-dev:003" ...`。
2. 卡牌会被 Template Haskell 自动发现并折叠进 `allPlayerCards` / `allInvestigators`，卡组导入时按 code 命中。
3. 把 arkham.build 导出的卡组 JSON（或 share 链接）导入 ArkhamHorror：
   - 已实现的 `:slug:NNN` 卡正常加载运行。
   - 未实现的卡会在导入时明确报错（HTTP 400 "not implemented yet: <code>"），不会静默跳过。

> 导入卡组的 JSON 必须是完整 `ArkhamDBDecklist` 结构：至少含 `id`、`name`、`investigator_code`、`slots`（`id`/`name` 缺失会让前端 `data.id.toString()` 抛异常导致无法保存）。

## 验收对照

| # | 标准 | 验证点 |
|---|---|---|
| 1 | 调查员 + 专属卡导出内容包 JSON | homebrew「导出 arkham.build 内容」 |
| 2 | arkham.build 导入成功、卡牌显示正确 | Settings → Fan-made content → Import |
| 3 | 按构筑规则组合法卡组并导出 | arkham.build `deck_options` + Export JSON |
| 4 | ArkhamHorror 已实现卡可运行、未实现清晰报错 | 卡组导入 400 报错 / 正常加载 |
| 5 | 端到端 README | 本文件 |

## 关键实现位置

- homebrew 导出器：`bin/content_package_manager.py` 的 `export_to_arkhambuild()`、`_format_build_code()`（code 格式集中于此）、`bin/card2arkhamdb.py` 的 `use_build_code` 支持。
- homebrew 路由：`POST /api/content-package/export-arkhambuild`。
- arkham.build 导入 schema：`shared/src/schemas/fan-made-project.schema.ts`。
- arkham.build 冒号 code 解析修复：`shared/src/lib/arkhamdb-card-fields.ts` 的 `splitCardCodes()`（`deck_requirements`/`restrictions`）+ `frontend/src/store/lib/fan-made-content.ts` 的签名卡校验。
- ArkhamHorror 卡组导入：`backend/arkham-api/library/Api/Handler/Arkham/Decks.hs`；Homebrew 折叠：`Arkham/Homebrew/Defs.hs`、`Arkham/PlayerCard.hs`、`Arkham/Investigator/Cards.hs`；卡图路径：`frontend/src/arkham/helpers.ts` 的 `cardImgPath()`。

## 限制与注意

- 卡图必须是公开 http(s) URL；`file://` 本地链接会在导出日志里告警，arkham.build 无法访问。
- 非标准双面独立背面卡的 code 暂沿用 `+b` 后缀（`:slug:NNNb`），如需多面 `a/b/c/d` 约定需另行处理。
- ArkhamHorror 的 Homebrew code 必须以 `:slug:` 开头（卡图/遭遇组路径依赖冒号解析），且以数字结尾（避免 `a/b/c/d` 面位歧义）。
- 卡牌效果只在 ArkhamHorror 的 Homebrew（Haskell）里实现，homebrew/arkham.build 只承载静态字段与构筑规则。
