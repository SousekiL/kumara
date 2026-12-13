# 湖南 · Horizon Arc 概念片（20 s）

一支 20 秒、1920×1080、24 fps、24 个镜头的原创概念宣传片。所有镜头用同一道"地平线弧线"做匹配剪辑，
弧线顶点锁在 (50 %, 50.5 %)，全部硬切。创意说明见 [`creative_direction.md`](creative_direction.md)。

| 交付物 | 文件 |
|---|---|
| 创意方向 | `creative_direction.md` |
| 分镜表 | `storyboard.csv`（由 `storyboard_data.py` 生成） |
| 生图提示词 | `image_prompts.json`（GPT Image / Seedream，含"带几何底图"和"纯文字"两版） |
| 视频提示词 | `video_prompts.json`（Seedance 图生视频，只给真正需要自然运动的镜头） |
| 时间线 | `timeline.json`（拍点、切点、每镜入出点、文字出现时间） |
| 几何底图 | `geometry_guides/`（flat / mid / steep，1536×1024 与 2048×1152，带标注版） |
| 素材 | `assets/`（字体、生成与渲染的画面；大文件不入库，可一键重建） |
| 组装 | `render.py` |
| 对齐 | `align.py` + `lib/arc.py` → `contact_sheet.jpg` |
| 成片 | `preview.mp4`（带 QA 叠加层）、`final.mp4`（干净版） |
| 质检 | `qa.py` → `qa/qa_report.md`、`qa/qa_report.json` |

## 当前状态（免费版）

24 个镜头都已有真实画面，没有占位卡：

- **10 个 Blender 镜头**（Cycles，正交相机，直接渲染在最终坐标里）：s06 辣椒、s08 漆盘、s11 釉下五彩、s12 苗银、
  s15 车头、s16 盾构刀盘、s17 橘、s19 荷叶、s20 苗鼓、s22 黑茶。
- **14 个程序化镜头**（Python 绘制）：s01 s02 s03 s04 s05 s07 s09 s10 s13 s14 s18 s21 s23 s24。
  其中 9 个原本计划用真实摄影或古画（s01 s02 s03 s04 s05 s10 s13 s14 s21），现在由程序化画面顶替。
  拿到付费生成的素材后，按下面的命名放进 `assets/raw/`，重跑三条命令就能自动替换。
- 配乐：`audio/score.py` 合成的原创配乐，0–16 s 渐强，16.0 s 骤停，17.5 s 回归。
- 质检：`qa/qa_report.md` 全部通过。弧顶偏差 ≤ 2.5 px（容差 3 px），镜内漂移 ≤ 0.5 px，只做了等比缩放和平移；
  23 个切点都是单帧硬切，全部落在半拍网格上；上半部明暗交替、留白达标；字号逐镜增大；
  −14 LUFS，峰值 −1.35 dBFS，16.0 s 骤停后 0.25 s 内下降 15.8 dB。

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
python3 align.py && python3 render.py && python3 qa.py
```

`BL_DRAFT=1 python3 shots/blender/render_all.py s11` 会以半分辨率渲染一张草稿，输出到 `qa/blender_draft/`。

## 手动或付费生成的素材怎么接入

所有路线最后都落到同一个位置，`render.py` 按以下顺序取第一个存在的素材：

1. `assets/video/<id>.mp4`：Seedance 片段（首帧必须用 `assets/aligned/<id>.png`）
2. `assets/aligned/<id>/NNNN.jpg`：序列帧（程序化或 Blender）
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

**视频（Seedance 图生视频）**：只用于 s01 s02 s05 s10（s24 可选）。首帧用对齐后的 `assets/aligned/<id>.png`，
提示词取 `video_prompts.json`，生成 4 s。成片存为 `assets/video/<id>.mp4`，`render.py` 会转成 24 fps 并按
`timeline.json` 取入点。生成后运行 `python3 align.py --check` 检查首、中、尾三帧的弧线有没有漂移。

**音乐**：存为 `audio/music_mix.wav`，`render.py` 会优先使用它。16.0 s 必须骤停，17.5 s 回归。

## 付费生成：预计成本（尚未执行，需要你批准）

| 项目 | 镜头 | 数量 | 单价 | 预计 | 账户余额 |
|---|---|---|---|---|---|
| GPT Image 静帧（imagegen-mx，gpt-image-2.6） | s01 s02 s03 s04 s05 s10 s13 s14 s21 | 9 镜 × 2 候选 = 18 张 | 工具没有返回单价，按你 mx 端点的计费 | 18 张 | 未知 |
| Seedance 2 Fast 图生视频（vidIQ） | s01 s02 s05 s10（+ s24 可选） | 4–5 段 × 4 s | 100 credits / 段 | 400–500 credits | **37 credits，不够** |
| ElevenLabs 音乐（eleven_music_v2_5） | 全片配乐 | 1 条，不满意再来 1 条 | 825 credits（约 0.15 美元） | 825–1650 credits | 约 76,500 credits |

视频额度不够时，可以先只做静帧。静帧对齐后已经能替换程序化画面，运动由 `render.py` 的颗粒和程序化光效补足。
也可以给 vidIQ 充值，或者在你自己的 Seedance 账户里用 `video_prompts.json` 手动生成，按上面的命名放回来。

## 目录

```
storyboard_data.py   唯一的数据源：24 个镜头、拍、色板、提示词
build_docs.py        → storyboard.csv / image_prompts.json / video_prompts.json / timeline.json
audio/score.py       → audio/score.wav + audio/beats.json（拍点表）
geometry_guides/     三种曲率的几何底图
lib/                 common（几何、颜色、噪声）、arc（弧线检测与对齐）、typeset（全部文字）
shots/nature.py      程序化：湖、天门洞、米点山、梯田、茶山、衡山、江豚、夜湖
shots/craft.py       程序化：稻穗、湘绣、帛书地图、窑火、土家织锦、烟花
shots/blender/       Blender 场景、批量渲染、s06 两遍光的混合
align.py             弧线对齐 + contact_sheet.jpg
render.py            组装、排字、编码 preview / final
qa.py                第 8 阶段质检
tools/fetch_fonts.py 下载字体并生成中文子集
```

## 许可与来源

- 字体：Noto Serif SC、Cormorant Garamond，SIL OFL 1.1（`assets/fonts/OFL-*.txt`）。仓库里放的是只含片中字符的
  Noto Serif SC 子集（314 KB），完整字体由 `tools/fetch_fonts.py` 下载。
- 画面与配乐：全部由本项目的代码和 Blender 场景生成，没有使用素材库、参考片的画面、Logo、音乐或文案。
- `assets/raw/web_manifest.json` 列出了研究笔墨与舆图风格时看过的公有领域、CC0 和 CC BY 扫描件（扫描件本身不入库），
  它们都没有进入成片。
- 方法参考：zahT3/china、wish-motion/skills（claude-promo）。借鉴的是共切点几何、按拍点排时间线、对齐和
  几何底图的工作方式，代码是本项目重新写的。
