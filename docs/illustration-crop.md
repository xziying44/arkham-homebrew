# 自动避开卡框，提取净插画

脚本读取整张卡图。它先校准当前印次的工坊模板，用 Alpha 和专用画窗排除标题、费用、徽章等，再在净区寻找人物或物件并取景。矩形框逐像素核验，疑似把多行规则文字裁入、配准不可靠或找不到可信画窗时标记为 `review`。主体放不进默认 16:9 净区时，可采用保住主体的自适应比例。输出尺寸为原卡对应像素。

## 安装与运行

在项目根目录运行以下命令。建议独立环境。

```sh
python3 -m venv .venv-illustration-crop
.venv-illustration-crop/bin/python -m pip install -r bin/requirements-illustration-crop.txt
.venv-illustration-crop/bin/python bin/auto_crop_illustration.py --help
```

使用已有工坊模板和本地卡表。图片名可直接是卡面编号。遇到同号异版时，可补充 `--season`、`--type`、`--side` 或 `--variant`。

```sh
.venv-illustration-crop/bin/python bin/auto_crop_illustration.py 01051.avif \
  --id 01051 --season 1 --type event --output 裁切结果
```

批输入支持图片目录、JSONL 和 JSON 对象数组。相对素材路径以清单目录为准。输出目录须为空或尚未创建。

```sh
.venv-illustration-crop/bin/python bin/auto_crop_illustration.py \
  --manifest 卡面.jsonl --output 批次结果
```

清单字段示例。

```json
{"source":"整卡/01051.avif","id":"01051","season":1,"type":"event"}
{"source":"整卡/01126b.avif","id":"01126b","season":1,"type":"location","side":"back"}
{"source":"整卡/样张.jpg","template":"模板/实际印次.png","aspect":"4:3"}
```

## 独立使用

便携 ZIP 保留相同的 `bin/` 结构和依赖清单。独立使用请提供对应印次的透明 PNG 模板或二值净画掩码。透明 PNG 应当以完全透明表示要保留的插画，且层内留有足够的可匹配框饰。黑白掩码以白色表示可裁区域，需要与源图或源图可辨识的白边内画布对应。纯掩码依赖该坐标关系，具有可见模板时才可用框层特征估计缩放和位移。

```sh
.venv-illustration-crop/bin/python bin/auto_crop_illustration.py 整张卡.avif \
  --template 透明模板.png --output 档案裁切
.venv-illustration-crop/bin/python bin/auto_crop_illustration.py 整张卡.avif \
  --mask 黑白掩码.png --output 掩码裁切
```

人脸以可选的 YuNet 模型辅助。本地已有模型可设 `ARKHAM_CROP_YUNET` 为该 ONNX 文件路径。无可用模型时仍可用画面显著性、物件分割等途径判断主体。脚本运行时不联网。

## 输出和验收

- `坐标.jsonl` 每行包含状态、来源、模板、配准分数与主体依据。坐标以左上角为原点，矩形为 `[x, y, width, height]`，单位为像素。
- `box`、`focus` 对应 EXIF 转正后的输入原图和对照图。`box_upright`、`focus_upright`、`faces_upright` 与 `objects_upright` 对应额外按 `rotation` 逆时针旋转后的图。 `template_transform` 从原尺寸模板投影到这一正向画布。`净插画/` 中的成图也使用正向方向。
- `对照/` 的红色区域在净区之外，绿色矩形是通过检查的最终裁区。 `review` 保留对照供核对。技术错误单独写为 `error`，其他卡继续处理。
- 第一次处理新模板时，优先看整卡和彩框叠层。对漂移过大的扫描、特殊全幅叠字、透明画窗不明确或主体被框体遮挡的牌面，提供更合适的模板或净区后重新运行。无画规则面无需裁切。
