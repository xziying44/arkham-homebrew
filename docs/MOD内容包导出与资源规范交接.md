# MOD 内容包导出（`ARKPACK1` `.pack`）与分型资源规范交接

本文档为 `arkham-homebrew` 制卡工具与 `ArkhamCore` / `ArkhamDesktop` 下游之间的正式交接说明，确保制卡工坊一键导出的内容包在二进制格式、目录白名单、校验摘要与分组挂载规则上与两端 100% 同构。

## 一、`ARKPACK1`（`.pack`）二进制容器格式

为避免对 `.avif/.webp/.jpg/.png` 等已高度压缩图像做二次 DEFLATE 或整包固实压缩（导致随机读图阻塞），导出包采用随机访问索引容器协议：

- **32 字节定长文件头（Little-Endian）**：
  - `0..7`：魔数 `b"ARKPACK\x01"`（8B）
  - `8..11`：`flags = 0`（`uint32LE`）
  - `12..15`：`indexStoredBytes`（`uint32LE`，`1 .. 16 MiB`）
  - `16..19`：`indexRawBytes`（`uint32LE`，`1 .. 32 MiB`）
  - `20..23`：`indexCrc32`（`uint32LE`，压缩索引的 CRC32）
  - `24..31`：`payloadBytes`（`uint64LE`，满足 `32 + indexStoredBytes + payloadBytes === fileSize`）
- **DEFLATE-raw 压缩 JSON 索引区（`32 .. 32 + indexStoredBytes`）**：
  - `manifest`：`schema: 1`、`id`、`version`、`kind`、`storyKind?`、`mount`、`series?`、`digest`（`sha256:` + 按码点排序的 `${rel}\0${sha256(raw)}\n` 摘要，与目录版完全一致）。
  - `entries`：`[[relPath, offset, storedBytes, rawBytes, codec, crc32], ...]`；`codec = 0`（`STORE`，位图零拷贝切片），`codec = 1`（`DEFLATE-RAW`，仅 `.svg` 且压缩更小时启用）。
- **与工坊工程 `.pack` 隔离**：工坊可编辑工程仍位于 `ContentPackage/*.pack`（UTF-8 JSON），导出的 `ARKPACK1` 二进制归档统一输出至 `<workspace>/mod_packs/<slug>/`。后端扫描器（`_update_pack_paths`、`find_packages_for_card`、`/api/content-package/all-encounter-groups`）会自动跳过 `mod_packs/` 与魔数 `b"ARKPACK\x01"` 文件。

## 二、资源包分型与目录白名单

- **全局禁用旧路径**：`boxes/`、`sets/`、`gallery/`。
- **故事包（`kind: "story"`，可选 `storyKind: "campaign" | "standalone" | "challenge" | "variant"`）**：
  - 必填：`encounter-sets/<code >.png`（至少 1 个，且与 `cards.json` 的每个 `encounter_code` 归一化匹配）；非 `variant` 包必填 `covers/<slug>.<ext>`。
  - 允许：`covers/`、`icons/`、`encounter-sets/`、`cards/`、`<lang>/cards/`、`backs/`、`portraits/`、`mini-cards/`、`location-lower/`、`chaos-tokens/`、`keys/`、`seals/`、`tarot/`、`<lang>/tarot/`、`use-icons/`、`extra/`。
- **调查员包（`kind: "investigator"`）**：
  - 必填：每张非隐藏、非重印玩家调查员卡须具备 `portraits/<shortCode>.jpg`（优先使用工作区显式文件或绑定/同名 `调查员小卡`，缺失时直接从原始无框插画按作者构图裁切生成 `468×741`（`12:19`）竖向立绘，背面缺失时生成同尺寸灰度版）。
  - 规范路径：包图标统一写入 `icons/<slug>.png`（不再使用历史名 `icons/000.png`，支持从包内单卡共有 `footer_icon_path` 自动回退）；封面支持 `banner_base64` 与本地图床 `http://localhost:*/api/image-host/steam/<rel>`；`定制卡` 写入 `customizations/<被定制主卡号>.avif`；`遭遇小卡` 及未匹配调查员的 `调查员小卡` 写入 `mini-cards/<shortCode>.jpg`。
  - 允许：`cards/`、`homebrew/<slug>/<lang>/cards/`、`portraits/`、`customizations/`、`homebrew/<slug>/<lang>/customizations/`、`use-icons/`、`icons/`、`covers/`、`mini-cards/`、`backs/`。
- **伴生 `core/<slug>/cards.json` 归一化**：剥离 `image_url` / `back_image_url` / `thumbnail_url` / `back_thumbnail_url` 外链；平行调查员统一输出 `alt_art_investigator: false` + `keywords: ["平行"]` + `alternate_of`；展开 `customization_text` 中的 `<fullname>` / `<名称>`；从正文兜底推导 `permanent` / `exceptional` / `myriad` / `bonded_to` / `restrictions`；独立背面子卡继承正面 `position` 并同步 `is_unique`。
- **混合包自动拆分**：选择 `auto` 且同时包含遭遇卡与玩家卡时，自动拆分为 `<slug>-story.pack` 与 `<slug>-investigator.pack`（共用 `mount: "homebrew/<slug>"` 与 `series: "<slug>"`）。

## 三、多包同级分组目录与直装挂载

`ArkhamDesktop` 与 `ArkhamCore` 均支持最多 **3 层同级分组目录**（允许目录名含连字符、空格或中文，严格拒绝符号链接）：

- 官方资源：`mod-assets/official-content/*.pack`（36 个官方 `.pack`）
- 第三方/自制资源：`mod-assets/<id>.pack` 或 `mod-assets/<group>/<id>.pack`（如 `mod-assets/homebrew/`）

## 四、一键导出入口（UI / API / CLI）

1. **工坊界面**：打开内容包 → **数字导出** → **MOD 内容包 (.pack)**，可配置分型（`auto` / `story` / `investigator`）、故事子类型、版本号、可选直装目录（相对路径以制卡器进程的工作目录为基准）与可选分组目录，点击导出即可生成、校验并可选原子同步。
2. **HTTP API**（示例假定服务从制卡项目根目录启动、桌面项目位于同级目录）：`POST /api/content-package/export-mod-pack`
   ```json
   {
     "package_path": "ContentPackage/MyGO！！！.pack",
     "kind": "auto",
     "story_kind": "campaign",
     "version": "0.1.0",
     "sync_mod_assets_dir": "../ArkhamDesktop/mod-assets",
     "mod_group": "homebrew"
   }
   ```
3. **CLI 入口**（从制卡项目根目录运行）：
   ```sh
   .venv/bin/python -m bin.mod_pack_exporter /path/to/workspace "ContentPackage/MyGO！！！.pack" \
     --kind auto --version 0.1.0 \
     --sync-dir ../ArkhamDesktop/mod-assets --group homebrew
   ```

## 五、实现与验证入口

- 核心实现：[bin/mod_pack_exporter.py](../bin/mod_pack_exporter.py)、[bin/content_package_manager.py](../bin/content_package_manager.py)、[bin/workspace_manager.py](../bin/workspace_manager.py)、[server.py](../server.py)
- 前端界面：[PackageEditor.vue](../arkham-app/src/components/PackageEditor.vue)、[content-package-service.ts](../arkham-app/src/api/content-package-service.ts)、[content-package.ts](../arkham-app/src/types/content-package.ts)
- 跨端互操作测试：[tests/test_mod_pack_export.py](../tests/test_mod_pack_export.py)（从制卡项目的同级目录查找 `ArkhamCore/tools/mod-assets.mjs` 和 `ArkhamDesktop/local-asset-packs.mjs`，两个入口均存在时联合校验 Python 导出的 `.pack` 归档）。
