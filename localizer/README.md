# 卡牌汉化

[扩展包批量重制、校样与验收](../docs/zh-rebuild.md) · [钥匙卡](../docs/missing-keys.md) · [遭遇小卡](../docs/encounter-mini.md)

## 导入整卡

在「卡牌语言 → 卡牌汉化 → 导入整卡」选择原图语言和制作语言。上传或拖入一张裁切到边、方向端正的卡牌正面，也可以选用配置目录 `build-images` 中已缓存的第二季基础游戏样本（12001 至 12015）。支持第一季和第二季的调查员、支援、事件、技能、敌人、诡计。文件格式为 PNG、JPEG、WebP 或 AVIF，上限 16 MB，短边至少 230 像素，最多 2400 万像素。

1. 本机按画面匹配卡库。无法确认时尝试 OCR 卡名，遇到同名卡可手动指定卡号。工作区的 `cards.json` 优先，同一编号覆盖配置目录中的记录。
2. 优先使用简中或英文卡库文本及数值，缺少译文则保留 OCR 原文。可选择「仅用 OCR 原文」跳过卡库。未命中卡库时，卡型与职阶是初步推测，数值使用默认值。OCR 不能保证识别图标、副标题或分开规则与风味文本，单张正面也无法还原未知卡背。
3. 检查卡号、卡型、职阶和卡框，改动后点「重新处理」。启用修复时使用本机 LaMa，按图源分辨率和卡包选择是否使用 Real-ESRGAN，原图不会发给外部 API。查看插画或卡面，点击「创建并编辑」后再写入工作区。遮挡处的补绘需要人工核对。

### 离线识别配置

非 Docker 版本需安装 `tesserocr==2.13.0` 和下文的 ONNX Runtime。安装脚本也会校验并下载 [Tesseract 快速识别模型](https://github.com/tesseract-ocr/tessdata_fast)，支持英、简中、繁中、法、德、意、波兰、西班牙语。其他语言的原文能否正确排版取决于应用内字体配置。

在配置目录准备好包含卡号和类型的 `cards.json`，再以本地卡图目录建立索引。每张图以卡号命名，例如 `12001.webp`。可提供多个目录，后面的同名图片优先。索引保存在 `localizer/card-index.npz`，更换卡图或卡库后重新执行。缺少索引时仍可手动输入卡号或使用 OCR。

```sh
python -m localizer.setup_models --config data
python -m localizer.recognition --config data ../ArkhamHorror/frontend/public/img/arkham/cards data/build-images
```

## 小说系列

在「卡牌语言 → 卡牌汉化 → 小说系列」选择 98001 至 98021。左边为英文原卡，右边为中文模板合成效果。首次读取某张卡时从 [arkham.build](https://arkham.build/card/98001) 的英文图片服务取得 WebP，缓存于配置目录的 `build-images`。应用从配置目录或工作区的双语 `cards.json` 数组读入数据。原图及卡片资料不上传。确认「创建并编辑」后才写入工作区根目录，卡名、文本、属性、插画均可再编辑，在「多语言」中可以查看英文。

### 两种修复流程

- 「AI 修复插画」仅在点击后启动本机 CPU 推理。第一季模板透明度和卡型规则生成遮挡蒙版，LaMa 补绘蒙版区，Real-ESRGAN 分块超分并回采样至两倍尺寸。右侧预览仍按制卡引擎原始尺寸渲染。遮挡处是推测，放大核对帽檐、眼睛、道具和边框后再保存。
- 「下载 Agent 素材包」导出当前卡的独立任务单、英文原图、画窗、蒙版、透明模板和双语 JSON。让图像代理按包内 agent.md 生成插画，经「导入修复插画」回填。该通道也可离线使用。文字提示词面向图像代理，本机神经网络直接使用图像和蒙版。

## 安装

Docker 版本已声明 ONNX Runtime。宿主机在项目根目录运行 `python -m localizer.setup_models --config data`。脚本核对 SHA-256 后将模型写入挂载目录。非 Docker 运行时安装 `onnxruntime==1.25.1` 并将 --config 指向 ARKHAM_CONFIG_DIR。没有模型时仍可下载任务包或导入插画。重建应用无需再次下载模型。

## 来源

- [LaMa ONNX](https://huggingface.co/sapienkit/LaMa-ONNX) 基于 Suvorov 等的 Resolution-robust Large Mask Inpainting with Fourier Convolutions，WACV 2022，训练数据来自 Zhou 等的 Places2，模型采用 Apache 2.0。
- [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) 使用 [Heliosoph 的 realesr-general-x4v3 ONNX 权重](https://huggingface.co/Heliosoph/realesrgan-onnx)，BSD 3-Clause。

## 第二季基础游戏

[重制流程、排版差异和验收记录](../docs/core-2026-reconstruction.md)包含整包批处理和单卡校准参数的更新方法。

## 幻梦境之力简中数据

在项目根目录运行 `python -m localizer.potd --json-only output/potd/cards.json`，将本地 `data/potd/english.json` 与 `localizer/potd_zh.json` 按卡号合并并检查图标、关键词格式和梦境费用。输出为独立的 JSON 数组，保留英文 `real_*` 字段。完整制图时也会在该包工作区内生成 `cards.json`。
