# 湖南 · Horizon Arc 概念片（20 s）

一支 20 秒、1920×1080、24 fps、24 个镜头的原创概念宣传片。所有镜头用同一道"地平线弧线"做匹配剪辑，
弧线顶点锁在 (50 %, 50.5 %)，全部硬切。创意说明见 [`creative_direction.md`](creative_direction.md)。

| 交付物 | 文件 |
|---|---|
| 创意方向 | `creative_direction.md` |
| 分镜表 | `storyboard.csv`（由 `storyboard_data.py` 生成） |
| 生图提示词 | `image_prompts.json`（GPT Image / Seedream，含"带几何底图"和"纯文字"两版） |
| 视频提示词 | `video_prompts.json`（图生视频提示词，只给需要自然运动的镜头；本片按要求不用 Seedance，未使用） |
| 时间线 | `timeline.json`（拍点、切点、每镜入出点、文字出现时间） |
| 几何底图 | `geometry_guides/`（flat / mid / steep，1536×1024 与 2048×1152，带标注版） |
| 素材 | `assets/`（字体、生成与渲染的画面；大文件不入库，可一键重建） |
| 组装 | `render.py` |
| 对齐 | `align.py` + `lib/arc.py` → `contact_sheet.jpg` |
| 成片 | `preview.mp4`（带 QA 叠加层）、`final.mp4`（干净版） |
| 质检 | `qa.py` → `qa/qa_report.md`、`qa/qa_report.json` |

## 当前状态

24 个镜头都是真实画面，没有占位卡：

- **8 个 GPT Image 镜头**（imagegen-mx 的 mx 端点，gpt-image-2.6，1536×1024，每镜 2 张候选，共 18 张）：
  s01 洞庭晨雾、s02 天门洞、s03 潇湘图、s04 紫鹊界梯田、s05 稻穗、s10 铜官窑、s13 茶山、s21 江豚。
  选中的那张存为 `assets/raw/<id>.png`（入库），其余候选在 `assets/raw/gen/`（不入库，只留提示词）。
  对齐只用等比缩放加平移；s10、s21 的主体弧线本来就更陡，曲率档改成了 steep；s03、s13 把放大限制在 1.52 倍以内，
  接受略紧一点的弧线（`align_hints.json`）。s03 加了一段"墨从山脊向下洇开"的光效（`shots/animate_stills.py`），
  只改墨色浓淡，像素不移动；墨迹以"每帧出现同样面积"的速度推进，正好在最后一帧铺满。
  s02 和 s03 弧线以上做了一道调色（`lib/arc.calm_upper`，参数在 `align_hints.json`）：弧线以上 12 px 外，
  s02 洞顶岩壁压到接近全黑、只留淡淡竖纹（分镜原本就要求这样，相当于按洞口亮处曝光），s03 绢底的织纹减到三成，
  让上半部分真正空着留给字。只调色调，不动几何，弧线本身一个像素都不改。
  其余静帧由 `render.py` 加一道缓慢移动的柔光和胶片颗粒。
- **s14 衡山**仍是程序化画面：两张生成图的山脊被松树和庙宇打断，弧顶偏差 26–38 px，不能用。
- **10 个 Blender 镜头**（Cycles，正交相机，直接渲染在最终坐标里）：s06 辣椒、s08 漆盘、s11 釉下五彩、s12 苗银、
  s15 车头、s16 盾构刀盘、s17 橘、s19 荷叶、s20 苗鼓、s22 黑茶。
- **6 个程序化镜头**（Python 绘制）：s07 s09 s14 s18 s23 s24。
- **不使用 Seedance**（按你的要求）。`video_prompts.json` 只作为文档保留。
- **配乐** `audio/music_mix.wav`：ElevenLabs Music 生成的一条 20 s 器乐（`audio/eleven/take1.mp3`，D 调，强拍落在整秒上），
  加上 `audio/score.py` 合成的节奏层（`audio/mix_eleven.py`）。这条生成的音乐没有按要求在 16.0 s 骤停，反而在 16.0 s
  打出全曲最响的一下，所以：0–16 s 用它的音色做主体，合成节奏层从 −10 dB 渐入推动渐强；16.0 s 两者一起在 15 ms 内切断，
  只留高通混响尾；17.5 s 回归时把它那一下重击压低 10 dB 放回来，和合成的低音 D、三音动机一起收尾。
  原来的纯合成配乐 `audio/score.wav` 仍保留，删掉 `music_mix.wav` 就会回退到它。
- 质检结果见 `qa/qa_report.md`。

## 重建

依赖：Python 3.11+，`numpy scipy opencv-python pillow soundfile pyloudnorm fonttools bpy`（Blender 4.x/5.x 的 pip 包），ffmpeg。

```bash
python3 tools/fetch_fonts.py
```

```bash
python3 build_docs.py && python3 audio/score.py
```

```bash
python3 shots/make_code_shots.py
```

```bash
python3 shots/blender/render_all.py && python3 shots/blender/lightmix.py
```

```bash
python3 audio/mix_eleven.py
```

```bash
python3 align.py && python3 shots/animate_stills.py && python3 render.py && python3 qa.py
```

`BL_DRAFT=1 python3 shots/blender/render_all.py s11` 会以半分辨率渲染一张草稿，输出到 `qa/blender_draft/`。

## 手动或付费生成的素材怎么接入

所有路线最后都落到同一个位置，`render.py` 按以下顺序取第一个存在的素材：

1. `assets/video/<id>.mp4`：图生视频片段（首帧必须用 `assets/aligned/<id>.png`；本片未使用）
2. `assets/aligned/<id>/NNNN.jpg`：序列帧（程序化、Blender，或 `shots/animate_stills.py` 给静帧做的光效）
3. `assets/aligned/<id>.png`：对齐后的静帧
4. 灰色占位卡

**静帧（GPT Image / Seedream）**

1. 从 `image_prompts.json` 取对应镜头的 `prompt_with_guide`，把 `geometry_guides/arc-<曲率>-2048x1152.png`
   作为版式参考图一起上传；工具不支持参考图时用 `prompt_text_only`。比例 16:9，尽量用最大尺寸。
2. 存为 `assets/raw/<id>.png`。多个候选可以存成 `<id>_a.png`、`<id>_b.png`，只有 `<id>.png` 会被使用。
3. 运行 `python3 align.py <id>`，它会找到主体自己的弧线，用等比缩放加平移把顶点锁到 (960, 545.4)，
   写出 `assets/aligned/<id>.png`，并在 `contact_sheet.jpg` 里画出弧线和偏差。偏差超过 3 px、放大超过 1.6 倍、
   或弧线比所属曲率档更陡时会标红，这时应该重新生成，而不是硬拉。检测不稳时，可以在 `align_hints.json` 里
   给出搜索范围（`crest_y`、`sag`、`crest_x`），或用 `manual` 直接指定。

**视频（图生视频，本片未使用，不用 Seedance）**：只适用于 s01 s02 s05 s10（s24 可选）。首帧用对齐后的 `assets/aligned/<id>.png`，
提示词取 `video_prompts.json`，生成 4 s。成片存为 `assets/video/<id>.mp4`，`render.py` 会转成 24 fps 并按
`timeline.json` 取入点。生成后运行 `python3 align.py --check` 检查首、中、尾三帧的弧线有没有漂移。

**音乐**：存为 `audio/music_mix.wav`，`render.py` 会优先使用它。16.0 s 必须骤停，17.5 s 回归。

## 付费生成：已执行的部分

| 项目 | 数量 | 实际花费 |
|---|---|---|
| GPT Image（imagegen-mx，gpt-image-2.6，quality high，1536×1024） | 9 镜 × 2 = 18 张，用了 8 张 | 端点没有返回单价，按你 mx 端点的计费 |
| ElevenLabs Music（eleven_music_v2_5，20 s，器乐，1 条） | 1 条 | 150 credits（约 0.03 美元；时长设为 20 s 后估价从 825 降到 275） |
| Seedance | 0 | 不使用 |

## 目录

```
storyboard_data.py   唯一的数据源：24 个镜头、拍、色板、提示词
build_docs.py        → storyboard.csv / image_prompts.json / video_prompts.json / timeline.json
audio/score.py       → audio/score.wav + audio/beats.json（拍点表）
audio/mix_eleven.py  ElevenLabs 生成的音乐 + 合成节奏层 → audio/music_mix.wav（成片用这条）
geometry_guides/     三种曲率的几何底图
lib/                 common（几何、颜色、噪声）、arc（弧线检测与对齐）、typeset（全部文字）
shots/nature.py      程序化：湖、天门洞、米点山、梯田、茶山、衡山、江豚、夜湖
shots/craft.py       程序化：稻穗、湘绣、帛书地图、窑火、土家织锦、烟花
shots/blender/       Blender 场景、批量渲染、s06 两遍光的混合
shots/animate_stills.py  生成静帧的光效动画（s03 墨色洇开）
align.py             弧线对齐 + contact_sheet.jpg
render.py            组装、排字、编码 preview / final
qa.py                第 8 阶段质检
tools/fetch_fonts.py 下载字体并生成中文子集
```

## 许可与来源

- 字体：Noto Serif SC、Cormorant Garamond，SIL OFL 1.1（`assets/fonts/OFL-*.txt`）。仓库里放的是只含片中字符的
  Noto Serif SC 子集（456 KB），完整字体由 `tools/fetch_fonts.py` 下载。
- 画面：8 个镜头是 gpt-image-2.6 按本项目的提示词生成的静帧，其余由本项目的代码和 Blender 场景生成。
  没有使用素材库、参考片的画面、Logo、音乐或文案。s03 是"董源笔意"的新画，不是任何真迹的复制。
- 配乐：ElevenLabs Music 按本项目的提示词生成的一条器乐，加本项目代码合成的节奏层（不含采样）。
  使用前请按你的 ElevenLabs 套餐确认商用授权。
- `assets/raw/web_manifest.json` 列出了研究笔墨与舆图风格时看过的公有领域、CC0 和 CC BY 扫描件（扫描件本身不入库），
  它们都没有进入成片。
- 方法参考：zahT3/china、wish-motion/skills（claude-promo）。借鉴的是共切点几何、按拍点排时间线、对齐和
  几何底图的工作方式，代码是本项目重新写的。
