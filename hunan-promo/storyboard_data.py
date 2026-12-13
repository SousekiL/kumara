"""Single source of truth for the film: 24 shots, their timing, look and prompts.

`python3 build_docs.py` turns this table into storyboard.csv, image_prompts.json,
video_prompts.json and timeline.json, so the four files can never disagree.

Timing is expressed in beats at 120 BPM. At 24 fps one beat is exactly 12 frames,
so every cut sits on a beat (or a half beat) with zero rounding.
"""

TITLE = "湖之南"
BPM = 120
FPS = 24
FRAMES_PER_BEAT = 12
DROP_BEAT = 32          # 16.0 s - title cut, music falls off a cliff
RETURN_BEAT = 35        # 17.5 s - one low note, signature appears
TOTAL_BEATS = 40        # 20.0 s

# The sentence the film says. Three rising beats, then the title answers it.
COPY = [
    # (first shot, last shot, zh, en)
    ("s08", "s12", "大湖", "the great lake"),
    ("s13", "s16", "以南", "to the south"),
    ("s17", "s23", "万物生长", "everything grows"),
]
TITLE_ZH, TITLE_EN = "湖南", "HUNAN"
TAGLINE_ZH, TAGLINE_EN = "大湖以南，万物生长", "South of the great lake, everything grows"
SEAL = "湘"

# routes: ai_video = GPT Image still -> Seedance; ai_still = GPT Image still (+ light code motion);
#         blender = Cycles render; code = Python procedural; scan = public-domain scan + code motion
SHOTS = [
    dict(id="s01", beats=4, name="洞庭晨雾·渔舟", tone="L", scale="宏观远景", arc="flat", arc_class="A 外轮廓",
         media="真实摄影", route="ai_video", free_route="code",
         palette=["#EFE7D6", "#D5DDD6", "#9DB8B2", "#F0D9C2"],
         subject="洞庭湖清晨的水平线，薄雾贴着湖面，一叶渔舟沿水平线自左向右滑行",
         motion="渔舟右移、雾气平移、水面碎光", eye=(0.26, 0.34),
         lower="the vast calm surface of Dongting Lake at dawn, pale celadon-grey water with long soft horizontal ripples, a thin band of mist lying on the horizon, one tiny wooden fishing sampan with a standing fisherman silhouetted on the horizon line at the left third",
         upper="an empty luminous silk-ivory dawn sky with a faint warm blush low on the right, no clouds",
         video="薄雾贴着湖面缓慢向右平移，小渔舟沿水平线匀速向右滑行约一个船身，水面碎光轻微闪烁"),
    dict(id="s02", beats=3, name="天门洞·吐雾", tone="D", scale="宏观景观", arc="steep", arc_class="B 内部结构弧",
         media="真实摄影", route="ai_video", free_route="code",
         palette=["#14181B", "#22292B", "#DCE6E4", "#9FB6B8"],
         subject="张家界天门山天门洞的拱顶：上方是黝黑岩壁，拱内是发亮的云雾，雾从洞中涌出",
         motion="云雾自洞内向右上翻涌", eye=(0.40, 0.55),
         lower="the luminous opening of Tianmen Cave, the giant natural rock arch of Tianmen Mountain in Zhangjiajie: bright pearl-white mist and pale sky glowing inside the arch, faint layered blue ridges far below",
         upper="the dark wet limestone cliff that forms the roof of the natural arch, near-black with subtle vertical streaks and a few tufts of vegetation hanging at the rim",
         video="云雾从洞内缓缓向右上方翻涌流出，岩壁完全不动，洞内亮度轻微起伏"),
    dict(id="s03", beats=3, name="《潇湘图》·墨色洇开", tone="L", scale="古画手稿", arc="mid", arc_class="C 连续平面",
         media="手稿/古画", route="ai_still", free_route="code",
         palette=["#D9C8A2", "#B9A77E", "#3B4A4D", "#1E2A2C"],
         subject="五代董源《潇湘图》式的浑圆远山：绢本上墨色自山脊向下洇开，米点一粒粒落下",
         motion="墨色沿带噪声的路径洇开，湿边略深", eye=(0.50, 0.50),
         lower="a single soft rounded hill from a tenth-century Chinese ink landscape handscroll in the manner of Dong Yuan's Xiao and Xiang Rivers: wet blue-grey ink washes, rows of small horizontal ink dots along the ridge, mist bands across the foot of the hill, painted on aged tan silk with visible weave",
         upper="bare aged tan silk, slightly mottled, no seals, no inscriptions",
         video=None),
    dict(id="s04", beats=2, name="紫鹊界梯田·蓝调水镜", tone="D", scale="宏观景观", arc="mid", arc_class="A 外轮廓",
         media="真实摄影", route="ai_still", free_route="code",
         palette=["#0E1A26", "#1F3440", "#6FA3B0", "#E9C7A0"],
         subject="新化紫鹊界梯田，蓝调时刻灌水的田块像一条条银蓝色的等高线叠成圆丘",
         motion="每块水田的反光轻微明灭", eye=(0.55, 0.62),
         lower="the flooded rice terraces of Ziquejie in Xinhua, Hunan at blue hour, seen from low: a rounded hill whose stacked terrace paddies are mirrors of silver-blue water separated by thin dark earthen bunds that follow the contours of the hill",
         upper="an empty deep navy blue-hour sky, perfectly smooth gradient, no clouds, no stars",
         video=None),
    dict(id="s05", beats=2, name="稻穗·微距", tone="L", scale="微距", arc="steep", arc_class="A 外轮廓",
         media="微距摄影", route="ai_video", free_route="code",
         palette=["#EFE9D8", "#E3E7DA", "#C9A04A", "#8A6A24"],
         subject="沉甸甸的金色稻穗弯成一道弧，谷粒密密地垂在弧线之下（杂交水稻的故乡）",
         motion="稻穗随风轻摆，谷粒微颤", eye=(0.60, 0.70),
         lower="an extreme macro of a heavy ripe golden rice panicle bowed into a smooth arch, cropped so close that its curved back forms the horizon and dense golden grains with fine awns hang below it filling the lower half",
         upper="a clean pale ivory sky, softly out of focus, nothing else",
         video="稻穗在微风里整体向右轻轻摆动再回正，谷粒和芒尖细微颤动，背景保持纯净"),
    dict(id="s06", beats=2, name="辣椒·晒秋", tone="D", scale="微距", arc="steep", arc_class="A 外轮廓",
         media="3D 渲染", route="blender", free_route="blender",
         palette=["#0D0A09", "#7A0F0B", "#C8321E", "#F06A3A"],
         subject="一堆晒着的红辣椒堆成圆顶，油亮的椒皮上滑过一道光",
         motion="主光自左向右扫过，高光在椒皮上流动", eye=(0.45, 0.75),
         lower="a heaped mound of glossy sun-dried red chili peppers, macro, each pepper curved and wrinkled with a small dry green stem, the top of the mound forming a smooth dome",
         upper="a pure near-black lacquer background",
         video=None),
    dict(id="s07", beats=2, name="湘绣·丝线", tone="L", scale="微距", arc="mid", arc_class="A 外轮廓",
         media="程序化图形", route="code", free_route="code",
         palette=["#EFE7D6", "#C8321E", "#E8742A", "#C9A04A"],
         subject="湘绣的丝线一根根铺开，从朱砂到稻金渐变，针脚自左向右生长",
         motion="丝线逐根出现，绣针在前沿起落", eye=(0.30, 0.85),
         lower="an extreme macro of Xiang embroidery: thousands of fine glossy silk threads laid side by side in a radiating fan, colour graduating from cinnabar red through orange to rice gold, the stitched edge forming a smooth dome on the cloth",
         upper="plain ivory silk ground fabric with a fine visible weave",
         video=None),
    dict(id="s08", beats=1.5, name="马王堆·云纹漆盘", tone="D", scale="器物特写", arc="mid", arc_class="A 外轮廓",
         media="3D 渲染", route="blender", free_route="blender",
         palette=["#0E0B0A", "#1A1412", "#C8321E", "#8E9A82"],
         subject="西汉黑地朱绘云纹漆盘，远处的盘沿就是那道弧，盘在缓缓转动",
         motion="漆盘匀速顺时针转动，漆面高光滑移", eye=(0.50, 0.70),
         lower="a Western Han dynasty black lacquer dish in the style of the Mawangdui finds, seen from a low angle so its far rim forms the horizon: glossy black lacquer painted with flowing cinnabar-red and grey-green cloud scrolls and concentric bands",
         upper="a deep lacquer-black background",
         video=None),
    dict(id="s09", beats=1.5, name="帛书地形图·九嶷山", tone="L", scale="手稿", arc="mid", arc_class="C 连续平面",
         media="手稿/程序化", route="code", free_route="code",
         palette=["#CDB98C", "#B7A273", "#2A211B", "#C8321E"],
         subject="向马王堆《地形图》致意的墨线舆图：层层鱼鳞弧画出九嶷山，水系自山下分流",
         motion="墨线自左向右一笔笔画出", eye=(0.35, 0.80),
         lower="an ancient Chinese map drawn in ink on tan silk in the manner of the Mawangdui topographic map: a mountain rendered as nested scalloped arcs, rivers as tapering ink lines flowing away from it, small square and round settlement symbols, a few cinnabar dots",
         upper="bare tan silk with faint fold lines",
         video=None),
    dict(id="s10", beats=1, name="铜官窑·窑火", tone="D", scale="中景", arc="steep", arc_class="B 内部结构弧",
         media="真实摄影", route="ai_video", free_route="code",
         palette=["#120C0A", "#3A1408", "#E8742A", "#FFD27A"],
         subject="长沙铜官窑的砖砌窑拱：上方是熏黑的砖拱，拱内窑火翻涌",
         motion="火舌向右上翻卷，火星上飘", eye=(0.55, 0.65),
         lower="roaring amber-orange kiln fire filling the firing chamber of an old Changsha Tongguan dragon kiln, rolling flames and drifting sparks, silhouettes of stacked saggars at the very bottom",
         upper="the soot-blackened brick arch of the kiln mouth, rows of old bricks barely lit by the fire below",
         video="窑内火舌持续向右上方翻卷，零星火星上飘，砖拱纹丝不动，不要新增烟雾遮挡砖拱"),
    dict(id="s11", beats=1, name="醴陵·釉下五彩", tone="L", scale="器物特写", arc="steep", arc_class="A 外轮廓",
         media="3D 渲染", route="blender", free_route="blender",
         palette=["#E4E7E2", "#F7F6F1", "#D9788A", "#6F9B7A"],
         subject="醴陵釉下五彩瓷瓶的肩部：薄胎白瓷上是水润的粉红花朵与青绿枝叶",
         motion="静帧（0.5 秒）", eye=(0.50, 0.70),
         lower="the rounded shoulder of a thin white Liling underglaze five-colour porcelain vase, extreme close-up so its top curve forms the horizon: soft watery pink blossoms, grey-green leaves and fine branches under a clear glassy glaze",
         upper="a clean pale grey-celadon studio background",
         video=None),
    dict(id="s12", beats=1, name="苗银·项圈", tone="D", scale="微距", arc="mid", arc_class="A 外轮廓",
         media="3D 渲染", route="blender", free_route="blender",
         palette=["#0B0B0D", "#2A2C30", "#C9CED3", "#FFFFFF"],
         subject="湘西苗族银项圈层层相套，绞丝纹上跳着冷白高光",
         motion="静帧（0.5 秒）", eye=(0.50, 0.72),
         lower="nested Miao silver neck rings from western Hunan lying on black velvet, seen from a low angle so the far edge of the largest ring forms the horizon: thick hand-twisted silver with engraved bands, crisp cold highlights",
         upper="black velvet falling into darkness",
         video=None),
    dict(id="s13", beats=1, name="茶山·晨雾", tone="L", scale="宏观景观", arc="mid", arc_class="A 外轮廓",
         media="真实摄影", route="ai_still", free_route="code",
         palette=["#E6E9E1", "#B9CDB4", "#5E8C5A", "#2F5A3A"],
         subject="安化茶山浑圆的山包，一垄垄茶树沿等高线排开，薄雾漫过",
         motion="静帧（0.5 秒）", eye=(0.48, 0.66),
         lower="a rounded tea hill in Anhua, Hunan in morning mist: neat rows of clipped tea bushes following the contours of the hill like green stripes, dew-fresh, soft light",
         upper="an empty pale misty white sky",
         video=None),
    dict(id="s14", beats=1, name="南岳衡山·祝融峰黎明", tone="D", scale="宏观景观", arc="mid", arc_class="A 外轮廓",
         media="真实摄影", route="ai_still", free_route="code",
         palette=["#0A0E18", "#182338", "#C8321E", "#F2B36B"],
         subject="黎明前的南岳祝融峰剪影，山脊上一座小小的石殿亮着灯",
         motion="静帧（0.5 秒）", eye=(0.50, 0.50),
         lower="the black silhouette of the rounded summit ridge of Zhurong Peak on Mount Heng (Nanyue) before dawn, pine trees fringing the ridge, one tiny stone temple with a single warm lit window on the crest",
         upper="a deep indigo pre-dawn sky with a thin ember-red band hugging the ridge, smooth gradient, no clouds",
         video=None),
    dict(id="s15", beats=1, name="株洲·高铁车头", tone="L", scale="器物特写", arc="steep", arc_class="A 外轮廓",
         media="3D 渲染", route="blender", free_route="blender",
         palette=["#E9EAE8", "#FFFFFF", "#C8321E", "#1B2126"],
         subject="正面平视的高速列车车头：白色车体的弧顶、一道朱砂色腰线和深色风挡",
         motion="静帧（0.5 秒）", eye=(0.50, 0.75),
         lower="the nose of a white high-speed train seen exactly head-on in a studio (Zhuzhou, Hunan builds China's electric locomotives): the smooth arched roof of the car body forms the horizon, glossy white paint, a dark wrap-around windscreen, one cinnabar-red stripe, two slim headlights",
         upper="a seamless pale grey studio backdrop",
         video=None),
    dict(id="s16", beats=1, name="长沙·盾构刀盘", tone="D", scale="工业特写", arc="mid", arc_class="A 外轮廓",
         media="3D 渲染", route="blender", free_route="blender",
         palette=["#0C0D0F", "#2B2F33", "#8C939A", "#E8742A"],
         subject="盾构机巨大的刀盘顶部：辐条、滚刀和钢板在暖色工作灯下缓缓转动",
         motion="刀盘顺时针转动约 4°", eye=(0.55, 0.70),
         lower="the top section of the giant steel cutterhead of a tunnel boring machine built in Changsha, facing the camera: radial steel spokes, rows of disc cutters, worn plates, lit by a warm work light from the side",
         upper="the darkness of the tunnel",
         video=None),
    dict(id="s17", beats=0.5, name="橘子洲·橘", tone="L", scale="微距", arc="steep", arc_class="A 外轮廓",
         media="3D 渲染", route="blender", free_route="blender",
         palette=["#DDE7E3", "#F29A2E", "#E9761A", "#FFD08A"],
         subject="一只橘子的表皮微距，油胞细密，像一颗橙色的星球",
         motion="静帧（0.25 秒）", eye=(0.50, 0.70),
         lower="an extreme macro of the skin of a fresh mandarin orange, cropped so close that only its top curved edge forms the horizon, glistening pores and oil glands",
         upper="a clean pale mist-celadon background",
         video=None),
    dict(id="s18", beats=0.5, name="土家织锦·西兰卡普", tone="D", scale="纹样", arc="flat", arc_class="C 连续平面",
         media="程序化图形", route="code", free_route="code",
         palette=["#0F0C0B", "#C8321E", "#C9A04A", "#2F6F73"],
         subject="湘西土家织锦的勾纹与菱形纹，沿着弧线一排排织过去",
         motion="静帧（0.25 秒）", eye=(0.50, 0.65),
         lower="Tujia brocade (xilankapu) from western Hunan: bold geometric hook and diamond motifs woven in cinnabar red, gold, teal and black, the upper selvedge of the cloth forming a gentle curve",
         upper="a near-black background",
         video=None),
    dict(id="s19", beats=0.5, name="湘莲·荷叶露珠", tone="L", scale="微距", arc="mid", arc_class="A 外轮廓",
         media="3D 渲染", route="blender", free_route="blender",
         palette=["#E3E9E2", "#7FB07A", "#3F7A4C", "#FFFFFF"],
         subject="一片荷叶的远缘成弧，叶脉向外放射，叶心托着几颗露珠",
         motion="静帧（0.25 秒）", eye=(0.50, 0.72),
         lower="a single large lotus leaf seen from a low angle so its far rim forms the horizon, matte waxy green with radiating veins, a few clear dew drops resting near the centre",
         upper="a soft pale grey-green misty background",
         video=None),
    dict(id="s20", beats=0.5, name="湘西苗鼓", tone="D", scale="器物特写", arc="mid", arc_class="A 外轮廓",
         media="3D 渲染", route="blender", free_route="blender",
         palette=["#0E0A09", "#8E1710", "#C8321E", "#D9C7A2"],
         subject="正对镜头的苗鼓鼓面上缘：朱漆鼓框、一圈铜钉和牛皮鼓面",
         motion="静帧（0.25 秒）", eye=(0.50, 0.70),
         lower="the top of a large Miao drum from western Hunan facing the camera: a cinnabar-red lacquered wooden hoop studded with a ring of brass nails, and the pale cowhide drumhead below it",
         upper="a near-black background",
         video=None),
    dict(id="s21", beats=0.5, name="洞庭江豚", tone="L", scale="自然特写", arc="steep", arc_class="A 外轮廓",
         media="真实摄影", route="ai_still", free_route="code",
         palette=["#E4E6E1", "#C6CFCE", "#5A6A73", "#2E3B43"],
         subject="江豚露出水面的脊背——没有背鳍，天生一道光滑的弧",
         motion="静帧（0.25 秒）", eye=(0.55, 0.62),
         lower="the smooth finless back of a Yangtze finless porpoise surfacing in Dongting Lake, wet blue-grey skin with a soft highlight, thin sheets of water sliding off, pale silver water around it",
         upper="an empty pale overcast silver sky",
         video=None),
    dict(id="s22", beats=0.5, name="安化黑茶·千两茶切片", tone="D", scale="微距", arc="mid", arc_class="A 外轮廓",
         media="3D 渲染", route="blender", free_route="blender",
         palette=["#0B0908", "#2A1C12", "#5A3A1E", "#C9A04A"],
         subject="安化千两茶的圆形切片，紧压的深褐茶叶间有点点金花",
         motion="静帧（0.25 秒）", eye=(0.50, 0.72),
         lower="a round slice of Anhua qianliang dark tea seen from a low angle so its far edge forms the horizon: densely compressed dark brown tea leaves and stems, a few golden specks, raking light",
         upper="a near-black background",
         video=None),
    dict(id="s23", beats=1, name="浏阳烟花", tone="D", scale="夜景", arc="steep", arc_class="A 外轮廓",
         media="程序化图形", route="code", free_route="code",
         palette=["#06070B", "#C8321E", "#F2B36B", "#FFF2CF"],
         subject="一朵浏阳菊花烟花开到最满，金色星点的外沿成弧，随后缓缓下坠",
         motion="星点由内向外撑满后下坠、拖尾、闪烁", eye=(0.50, 0.55),
         lower="a single huge golden chrysanthemum firework from Liuyang at full bloom, its outer shell of sparks forming a dome, trails streaming back towards the burst centre below the frame",
         upper="a pure black night sky",
         video=None),
    dict(id="s24", beats=8, name="洞庭夜·回到湖上", tone="D", scale="宏观远景", arc="flat", arc_class="A 外轮廓",
         media="程序化图形", route="code", free_route="code",
         palette=["#07090D", "#10161C", "#2A1A14", "#F2B36B"],
         subject="烟花的余烬落回湖面；夜里的洞庭水平线，一圈涟漪慢慢散开，片名出现",
         motion="余烬下落并在水中成倒影，17.5 秒处一圈涟漪散开", eye=(0.50, 0.52),
         lower="the still black surface of Dongting Lake at night, a faint ember-coloured afterglow on the horizon and its long soft reflection, a single ring of ripples",
         upper="an empty near-black night sky",
         video="最后的金色余烬缓缓落向水平线并熄灭，水面倒影轻微晃动，随后一圈涟漪自画面中央缓缓散开"),
]

# ---------------------------------------------------------------- prompt builders
NEG = ("no text, no letters, no numbers, no logo, no watermark, no frame, no border, no people facing camera, "
       "no lens flare, no tilted horizon, no objects in the upper half of the image")

GEOMETRY = {
    "flat": "a very gentle, almost flat convex curve (like the horizon of a huge lake): at the left and right image edges it sits only about 6% of the image height lower than at the centre",
    "mid": "a broad convex arc (like the crest of a hill): at the left and right image edges it sits about 15% of the image height lower than at the centre",
    "steep": "a pronounced convex dome (like the top of a fruit in macro): at the left and right image edges it sits about 28% of the image height lower than at the centre",
}

def image_prompt(s, with_guide: bool) -> str:
    internal = s["arc_class"].startswith("B")
    photo = {"真实摄影": "Photorealistic documentary photograph, natural light, fine detail.",
             "微距摄影": "Photorealistic macro photograph, shallow depth of field kept behind the subject, crisp texture along the curve.",
             "手稿/古画": "Looks like a museum scan of a real handscroll, flat even lighting, no modern elements.",
             "手稿/程序化": "Looks like a museum scan of a real ancient manuscript on silk, flat even lighting.",
             "3D 渲染": "Studio product photograph, physically plausible materials and soft box lighting.",
             "程序化图形": "Clean, precise, graphic."}[s["media"]]
    if with_guide:
        head = ("Use the input image strictly as a layout guide: keep the exact curved boundary in the exact same "
                "position and curvature. ")
        if internal:
            body = (f"One large subject fills the whole 16:9 frame. Render the light-grey upper region as {s['upper']}. "
                    f"Render the dark-grey lower region as {s['lower']}. The curve is an internal structural boundary of the subject.")
        else:
            body = (f"Replace the dark-grey lower region with {s['lower']}. "
                    f"Replace the light-grey upper region with {s['upper']}.")
    else:
        head = ("Wide 16:9 composition, locked-off camera, perfectly level. The picture is divided by ONE continuous "
                f"smooth curve that runs across the full width: {GEOMETRY[s['arc']]}. The highest point of the curve is "
                "exactly at the horizontal centre of the image and almost exactly at half height (50.5%). ")
        body = (f"Below the curve: {s['lower']}. Above the curve: {s['upper']}. "
                "The curve must be the subject's own natural shape, not a drawn line. "
                "The upper half stays completely empty and even so that large type can sit there.")
    return f"{head}{body} {photo} Colour palette: {', '.join(s['palette'])}. {NEG}."

def video_prompt_zh(s) -> str:
    return ("摄影机完全锁死在三脚架上，零推拉、零摇移、零旋转、零晃动；画面正中那道弧线一个像素都不能偏移，"
            f"上半幅保持干净不新增任何物体。只让这一处运动：{s['video']}。保留首帧的全部细节，不要切镜，不要文字。")

MOTION_EN = {
    "s01": "the thin mist drifts slowly to the right along the lake surface, the small sampan glides steadily right along the horizon by about one boat length, small glints flicker on the water",
    "s02": "the mist inside the rock arch billows slowly out towards the upper right; the rock itself never moves; the brightness inside the arch breathes slightly",
    "s05": "the whole rice ear sways gently to the right in a light breeze and settles back, grains and awns tremble slightly, the background stays clean",
    "s10": "flames inside the kiln keep curling up to the right, a few sparks drift upward, the brick arch stays perfectly still, no smoke covers the arch",
    "s24": "the last golden embers fall slowly towards the horizon and die out, reflections on the water shimmer slightly, then one ripple ring spreads slowly from the centre of the frame",
}


def video_prompt_en(s) -> str:
    return ("Fixed static camera locked on a tripod: zero zoom, zero pan, zero rotation, zero shake, no cut. "
            "Keep the curved horizon boundary at exactly the same pixel position for the whole clip and keep the upper half clean. "
            f"Only this moves: {MOTION_EN.get(s['id'], s['motion'])}. Keep every detail of the first frame. No text.")
