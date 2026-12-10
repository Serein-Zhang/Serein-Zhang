#!/usr/bin/env python3
"""生成个人主页 README 用的 SVG 素材（明、暗各一份）。

用法：python3 tools/build_assets.py
输出：assets/hero-{light,dark}.svg、assets/card-<项目>-{light,dark}.svg

卡片是半透明的玻璃：没有不透明底色，也没有描边，四周羽化，
GitHub 页面的背景色逐渐过渡到玻璃里；玻璃下面有缓慢漂移的环境光。
只用系统字体，不引用外部资源，不用滤镜。改文案或配色后重新运行即可。
"""
from __future__ import annotations

import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets"

SANS = ("-apple-system,BlinkMacSystemFont,'SF Pro Display','PingFang SC','Hiragino Sans GB',"
        "'Noto Sans CJK SC','Microsoft YaHei','Segoe UI',Helvetica,Arial,sans-serif")
MONO = "'SF Mono',ui-monospace,Menlo,Consolas,'Liberation Mono','PingFang SC','Microsoft YaHei',monospace"

# 文字与强调色。三个项目各有一个颜色：Halcyon 用它应用里的青色，
# ProTools-MCP 用封面里的绿色，think3 用头图里的金色。
THEMES = {
    "dark": dict(
        mode="dark", ink="#eceef1", soft="#aab0ba", dim="#8a909b", mute="#6c727e", gold="#e2bb66",
        halcyon="#38c5ec", protools="#63d3a0", think3="#e2bb66",
        panel=("#ffffff", .055), glow=.30, under=.34,
    ),
    "light": dict(
        mode="light", ink="#15171c", soft="#535966", dim="#6f7582", mute="#8b909c", gold="#9a6f12",
        halcyon="#0a8ab0", protools="#1c8f61", think3="#a87a14",
        panel=("#10131a", .045), glow=.24, under=.20,
    ),
}

TOP, BOTTOM = 0, 0       # 卡片上下额外留出的透明边


def f(x: float) -> str:
    """坐标保留一位小数，去掉多余的 0。"""
    s = f"{x:.1f}"
    return s[:-2] if s.endswith(".0") else s


def bars(rng: random.Random, x0: float, x1: float, mid: float, half: float, step: float = 4.0) -> str:
    """一段波形：若干条以 mid 为中线的竖线，返回 path 的 d。"""
    d = []
    n = int((x1 - x0) / step)
    level = 0.5
    for i in range(n):
        level = min(1.0, max(0.08, level + rng.uniform(-0.22, 0.22)))
        envelope = 0.35 + 0.65 * abs(math.sin(i / n * math.pi * rng.choice((1, 1, 2))))
        h = max(1.0, half * level * envelope * rng.uniform(0.55, 1.0))
        x = x0 + i * step
        d.append(f"M{f(x)} {f(mid - h)}V{f(mid + h)}")
    return "".join(d)


def sector(cx: float, cy: float, r1: float, r2: float, a0: float, a1: float) -> str:
    """环形扇面（角度制，0° 朝右，负值朝上）。"""
    def pt(r: float, a: float) -> str:
        return f"{f(cx + r * math.cos(math.radians(a)))} {f(cy + r * math.sin(math.radians(a)))}"
    return (f"M{pt(r1, a0)}L{pt(r2, a0)}A{f(r2)} {f(r2)} 0 0 1 {pt(r2, a1)}"
            f"L{pt(r1, a1)}A{f(r1)} {f(r1)} 0 0 0 {pt(r1, a0)}Z")


def arc(cx: float, cy: float, r: float, a0: float, a1: float) -> str:
    def pt(a: float) -> str:
        return f"{f(cx + r * math.cos(math.radians(a)))} {f(cy + r * math.sin(math.radians(a)))}"
    large = 1 if abs(a1 - a0) > 180 else 0
    return f"M{pt(a0)}A{f(r)} {f(r)} 0 {large} 1 {pt(a1)}"


# ---------------------------------------------------------------- 玻璃

def _ramp(lo: float, hi: float, rising: bool) -> str:
    """蒙版用的渐变色标：在 lo 到 hi 之间平滑地从透明过渡到不透明（或反过来）。"""
    steps = ((0, 0), (.25, .16), (.5, .5), (.75, .84), (1, 1))
    out = []
    for k, v in steps:
        out.append(f'<stop offset="{lo + (hi - lo) * k:.4f}" stop-color="#fff" stop-opacity="{v if rising else 1 - v}"/>')
    return "".join(out)


def glass(t: dict, W: int, H: int, R: int, F: int, glows: tuple) -> tuple[str, str, str]:
    """一块没有描边的玻璃：四周用蒙版羽化，页面背景逐渐过渡到玻璃里。返回 (defs, css, 图形)。

    R：圆角半径；F：羽化宽度（F <= R，且 H >= 2R）。
    glows：((颜色, cx, cy, r, 漂移dx, 漂移dy, 秒), ...)，是玻璃下面的环境光。
    """
    dark = t["mode"] == "dark"
    css, shapes = [], []

    # 羽化蒙版：九宫格。四条边用线性渐变，四个角用径向渐变，中间全不透明，不用滤镜。
    e = F / R
    defs = [
        f'<linearGradient id="mt" x1="0" y1="0" x2="0" y2="1">{_ramp(0, e, True)}</linearGradient>',
        f'<linearGradient id="mb" x1="0" y1="0" x2="0" y2="1">{_ramp(1 - e, 1, False)}</linearGradient>',
        f'<linearGradient id="ml" x1="0" y1="0" x2="1" y2="0">{_ramp(0, e, True)}</linearGradient>',
        f'<linearGradient id="mr" x1="0" y1="0" x2="1" y2="0">{_ramp(1 - e, 1, False)}</linearGradient>',
    ]
    for name, cx, cy in (("ctl", 1, 1), ("ctr", 0, 1), ("cbl", 1, 0), ("cbr", 0, 0)):
        defs.append(f'<radialGradient id="{name}" cx="{cx}" cy="{cy}" r="1">{_ramp(1 - e, 1, False)}</radialGradient>')
    defs.append(
        f'<mask id="soft" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
        f'<rect x="{R}" y="{R}" width="{W - 2 * R}" height="{H - 2 * R}" fill="#fff"/>'
        f'<rect x="{R}" y="0" width="{W - 2 * R}" height="{R}" fill="url(#mt)"/>'
        f'<rect x="{R}" y="{H - R}" width="{W - 2 * R}" height="{R}" fill="url(#mb)"/>'
        f'<rect x="0" y="{R}" width="{R}" height="{H - 2 * R}" fill="url(#ml)"/>'
        f'<rect x="{W - R}" y="{R}" width="{R}" height="{H - 2 * R}" fill="url(#mr)"/>'
        f'<rect x="0" y="0" width="{R}" height="{R}" fill="url(#ctl)"/>'
        f'<rect x="{W - R}" y="0" width="{R}" height="{R}" fill="url(#ctr)"/>'
        f'<rect x="0" y="{H - R}" width="{R}" height="{R}" fill="url(#cbl)"/>'
        f'<rect x="{W - R}" y="{H - R}" width="{R}" height="{R}" fill="url(#cbr)"/></mask>')

    shapes.append('<g mask="url(#soft)">')
    # 亮色页面是纯白：铺一层很淡的灰，让玻璃和页面分得开。暗色下靠下面那层半透明白。
    if not dark:
        shapes.append(f'<rect width="{W}" height="{H}" fill="#10131a" fill-opacity=".04"/>')

    # 环境光：径向渐变的圆，缓慢来回漂移。
    for i, (color, cx, cy, r, dx, dy, secs) in enumerate(glows):
        defs.append(f'<radialGradient id="g{i}"><stop offset="0" stop-color="{color}" stop-opacity="{t["glow"]}"/>'
                    f'<stop offset=".55" stop-color="{color}" stop-opacity="{t["glow"] * .32:.3f}"/>'
                    f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')
        css.append(f".g{i}{{animation:g{i} {secs}s ease-in-out infinite alternate}}"
                   f"@keyframes g{i}{{to{{transform:translate({dx}px,{dy}px)}}}}")
        shapes.append(f'<circle class="g{i}" cx="{cx}" cy="{cy}" r="{r}" fill="url(#g{i})"/>')

    # 玻璃本体：斜向的半透明白，左上角一片柔光。
    a, b, c = (.10, .035, .065) if dark else (.62, .30, .46)
    defs.append('<linearGradient id="pane" x1="0" y1="0" x2="1" y2="1">'
                f'<stop offset="0" stop-color="#fff" stop-opacity="{a}"/>'
                f'<stop offset=".45" stop-color="#fff" stop-opacity="{b}"/>'
                f'<stop offset="1" stop-color="#fff" stop-opacity="{c}"/></linearGradient>')
    defs.append('<radialGradient id="sheen" cx=".1" cy="-.25" r=".9">'
                f'<stop offset="0" stop-color="#fff" stop-opacity="{.13 if dark else .55}"/>'
                '<stop offset=".6" stop-color="#fff" stop-opacity="0"/></radialGradient>')
    shapes.append(f'<rect width="{W}" height="{H}" fill="url(#pane)"/><rect width="{W}" height="{H}" fill="url(#sheen)"/>')
    shapes.append('</g>')
    return "".join(defs), "".join(css), "".join(shapes)


def panel(t: dict, x: float, y: float, w: float, h: float, rx: float = 6) -> str:
    """玻璃上的第二层小面板（轨道、名称牌）。"""
    color, op = t["panel"]
    hi = "" if t["mode"] != "dark" else (
        f'<path d="M{f(x + rx)} {f(y + .6)}H{f(x + w - rx)}" stroke="#fff" stroke-opacity=".12" stroke-width="1"/>')
    return f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{rx}" fill="{color}" fill-opacity="{op}"/>{hi}'


def wrap(W: int, H: int, title: str, desc: str, defs: str, css: str, body: str) -> str:
    total = TOP + H + BOTTOM
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{total}" viewBox="0 0 {W} {total}" '
            f'role="img" aria-labelledby="t d"><title id="t">{title}</title><desc id="d">{desc}</desc>'
            f'<defs>{defs}</defs><style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<g transform="translate(0 {TOP})">{body}</g></svg>')


# ---------------------------------------------------------------- 横幅

def hero(t: dict) -> str:
    W, H = 1200, 416
    X0, X1 = 120.0, 1136.0          # 时间线左右边界
    SECONDS = 10
    PPS = (X1 - X0) / SECONDS       # 每秒像素
    TRACK_H, TRACKS_Y = 30, (266, 304, 342)
    rng = random.Random(412)

    def sx(sec: float) -> float:
        return X0 + sec * PPS

    defs, css, o_glass = glass(t, W, H, 84, 56, (
        (t["gold"], 250, 90, 360, 80, 40, 23),
        (t["halcyon"], 1010, 60, 320, -90, 50, 29),
        (t["protools"], 640, 440, 340, 110, -40, 26),
    ))
    o = [o_glass]

    css += (".ph{animation:ph 10s linear infinite}"
            ".sec{animation:sec 10s steps(10,end) infinite}"
            ".fr{animation:fr 1s steps(24,end) infinite}"
            f"@keyframes ph{{to{{transform:translateX({f(X1 - X0)}px)}}}}"
            "@keyframes sec{to{transform:translateY(-480px)}}"
            "@keyframes fr{to{transform:translateY(-1152px)}}"
            f"@media (prefers-reduced-motion:reduce){{.ph{{transform:translateX({f(4.2 * PPS)}px)}}}}")

    # 名字与一句话
    o.append(f'<text x="62" y="124" fill="{t["ink"]}" font-family="{SANS}" font-size="78" '
             f'font-weight="700" letter-spacing="-2.4">Serein Zhang</text>')
    o.append(f'<text x="66" y="176" fill="{t["ink"]}" font-family="{SANS}" font-size="27" '
             f'font-weight="500" letter-spacing=".5">一只影视人，也写工具。</text>')
    o.append(f'<text x="66" y="210" fill="{t["dim"]}" font-family="{SANS}" font-size="17" '
             f'letter-spacing=".2">Film by trade. Tools for macOS, Pro Tools and AI agents.</text>')

    # 时间码计数器：一块小玻璃；每个字符占一格，换字体也不会错位。
    CELL, CX0, CY = 22, 1118 - 11 * 22, 112
    o.append(panel(t, CX0 - 18, CY - 44, 11 * CELL + 36, 64, 14))
    defs += (f'<clipPath id="cs"><rect x="{CX0 + 7 * CELL}" y="{CY - 36}" width="{CELL}" height="46"/></clipPath>'
             f'<clipPath id="cf"><rect x="{CX0 + 9 * CELL}" y="{CY - 36}" width="{2 * CELL}" height="46"/></clipPath>')
    o.append(f'<g fill="{t["ink"]}" fill-opacity=".86" font-family="{MONO}" font-size="34" text-anchor="middle">')
    for i, ch in enumerate("01:00:0"):
        o.append(f'<text x="{f(CX0 + i * CELL + CELL / 2)}" y="{CY}">{ch}</text>')
    o.append(f'<text x="{f(CX0 + 8 * CELL + CELL / 2)}" y="{CY}">:</text>')
    o.append('<g clip-path="url(#cs)"><g class="sec">')
    for n in range(10):
        o.append(f'<text x="{f(CX0 + 7 * CELL + CELL / 2)}" y="{CY + n * 48}">{n}</text>')
    o.append('</g></g><g clip-path="url(#cf)"><g class="fr">')
    for n in range(24):
        a, b = divmod(n, 10)
        o.append(f'<text x="{f(CX0 + 9 * CELL + CELL / 2)}" y="{CY + n * 48}">{a}</text>'
                 f'<text x="{f(CX0 + 10 * CELL + CELL / 2)}" y="{CY + n * 48}">{b}</text>')
    o.append('</g></g></g>')
    o.append(f'<text x="1136" y="158" fill="{t["mute"]}" font-family="{MONO}" font-size="12.5" '
             f'letter-spacing="2.2" text-anchor="end">23.976 FPS · LOOP</text>')

    # 标尺
    ticks = []
    for i in range(SECONDS * 2 + 1):
        x = sx(i / 2)
        ticks.append(f"M{f(x)} {256 - (7 if i % 2 == 0 else 4)}V256")
    o.append(f'<path d="M{f(X0)} 256H{f(X1)}{"".join(ticks)}" fill="none" stroke="{t["ink"]}" stroke-opacity=".2" stroke-width="1.4"/>')
    o.append(f'<g fill="{t["mute"]}" font-family="{MONO}" font-size="11.5" letter-spacing=".4">')
    for s in range(0, SECONDS, 2):
        o.append(f'<text x="{f(sx(s) + 5)}" y="240">01:00:{s:02d}:00</text>')
    o.append('</g>')

    # 轨道名与轨道
    o.append(f'<g fill="{t["mute"]}" font-family="{MONO}" font-size="13" letter-spacing="1">')
    for name, y in zip(("V1", "A1", "T1"), TRACKS_Y):
        o.append(f'<text x="66" y="{y + TRACK_H / 2 + 4.5:.1f}">{name}</text>')
    o.append('</g>')
    for y in TRACKS_Y:
        o.append(panel(t, X0, y, X1 - X0, TRACK_H))

    # V1：画面片段
    cuts = (0, 1.7, 3.5, 5.2, 6.7, 8.4, 10)
    y = TRACKS_Y[0]
    o.append(f'<g fill="{t["ink"]}" fill-opacity=".09" stroke="{t["ink"]}" stroke-opacity=".26" stroke-width="1.2">')
    for a, b in zip(cuts, cuts[1:]):
        o.append(f'<rect x="{f(sx(a) + 1.5)}" y="{y + 2}" width="{f(sx(b) - sx(a) - 3)}" height="{TRACK_H - 4}" rx="4.5"/>')
    o.append('</g>')

    # A1：声音片段与波形
    cuts = (0, 3.5, 6.7, 10)
    y = TRACKS_Y[1]
    wave = []
    o.append(f'<g fill="{t["ink"]}" fill-opacity=".05" stroke="{t["ink"]}" stroke-opacity=".2" stroke-width="1.2">')
    for a, b in zip(cuts, cuts[1:]):
        o.append(f'<rect x="{f(sx(a) + 1.5)}" y="{y + 2}" width="{f(sx(b) - sx(a) - 3)}" height="{TRACK_H - 4}" rx="4.5"/>')
        wave.append(bars(rng, sx(a) + 9, sx(b) - 7, y + TRACK_H / 2, TRACK_H / 2 - 5))
    o.append('</g>')
    o.append(f'<path d="{"".join(wave)}" stroke="{t["ink"]}" stroke-opacity=".5" stroke-width="1.8" stroke-linecap="round"/>')

    # T1：三个项目，各用自己的颜色（和下面三张项目条对应）
    y = TRACKS_Y[2]
    clips = (("Halcyon", "halcyon", 0.5, 2.9), ("ProTools-MCP", "protools", 3.5, 6.7), ("think3", "think3", 7.3, 9.3))
    for name, key, a, b in clips:
        o.append(f'<rect x="{f(sx(a))}" y="{y + 2}" width="{f(sx(b) - sx(a))}" height="{TRACK_H - 4}" rx="4.5" '
                 f'fill="{t[key]}" fill-opacity=".2" stroke="{t[key]}" stroke-width="1.4"/>')
        o.append(f'<text x="{f(sx(a) + 12)}" y="{y + TRACK_H / 2 + 5:.1f}" fill="{t["ink"]}" font-family="{SANS}" '
                 f'font-size="15" font-weight="600" letter-spacing=".2">{name}</text>')

    # 播放头
    o.append(f'<g class="ph"><path d="M{f(X0)} 252V{TRACKS_Y[2] + TRACK_H + 8}" stroke="{t["gold"]}" stroke-width="1.6"/>'
             f'<path d="M{f(X0 - 5.5)} 246h11v6l-5.5 6.5l-5.5 -6.5z" fill="{t["gold"]}"/></g>')

    return wrap(W, H, "Serein Zhang — 一只影视人，也写工具。",
                "一块没有描边、四周淡入页面的玻璃面板，下面有缓慢漂移的环境光。面板上是一条剪辑时间线：画面轨、声音轨，"
                "以及第三条轨道上的三个片段 Halcyon、ProTools-MCP、think3。播放头循环扫过十秒，"
                "时间码从 01:00:00:00 开始计数。图形仅为示意。",
                defs, css, "".join(o))


# ---------------------------------------------------------------- 项目条

def card(t: dict, key: str, index: str, tag: str, name: str, sub: str, motif) -> str:
    W, H = 1200, 200
    color = t[key]
    defs, css, o_glass = glass(t, W, H, 72, 44, (
        (color, 960, 90, 300, -70, 26, 21),
        (color, 120, 260, 240, 90, -30, 27),
    ))
    m_css, m_body = motif(t, color)
    body = "".join([
        o_glass,
        f'<text x="58" y="58" font-family="{MONO}" font-size="14.5" letter-spacing="2.4">'
        f'<tspan fill="{color}">{index}</tspan><tspan fill="{t["dim"]}" dx="14">{tag}</tspan></text>',
        f'<text x="55" y="120" fill="{t["ink"]}" font-family="{SANS}" font-size="52" font-weight="700" '
        f'letter-spacing="-1.4">{name}</text>',
        f'<text x="58" y="160" fill="{t["soft"]}" font-family="{SANS}" font-size="21" letter-spacing=".4">{sub}</text>',
        m_body,
    ])
    return wrap(W, H, f"{name} — {sub}", "半透明玻璃卡片，下面是项目颜色的环境光。图形仅为示意。", defs, css + m_css, body)


def motif_halcyon(t: dict, color: str) -> tuple[str, str]:
    """折扇（Halcyon 图标）外加一圈会起伏的转速表。"""
    cx, cy, a0, a1 = 968.0, 170.0, -156.0, -24.0
    n, gap, r = 5, 3.4, 134.0
    span = (a1 - a0 - gap * (n - 1)) / n
    o = [f'<g fill="{t["ink"]}">']
    for i in range(n):
        s = a0 + i * (span + gap)
        o.append(f'<path d="{sector(cx, cy, 24, 117, s, s + span)}"/>')
    o.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="8.5"/></g>')
    # 转速表：指示弧在 lo 和 hi 两个角度之间来回，末端圆点跟着转。
    lo, hi = -100.0, -52.0
    length = r * math.radians(a1 - a0)

    def off(a: float) -> float:
        return length * (1 - (a - a0) / (a1 - a0))

    css = (f".rpm{{stroke-dasharray:{f(length)} {f(length)};stroke-dashoffset:{f(off(lo))};"
           "animation:rpm 6s ease-in-out infinite alternate}"
           f"@keyframes rpm{{to{{stroke-dashoffset:{f(off(hi))}}}}}"
           f".dot{{transform-origin:{f(cx)}px {f(cy)}px;animation:dot 6s ease-in-out infinite alternate}}"
           f"@keyframes dot{{to{{transform:rotate({f(hi - lo)}deg)}}}}")
    o.append(f'<path d="{arc(cx, cy, r, a0, a1)}" fill="none" stroke="{t["ink"]}" stroke-opacity=".16" stroke-width="2.4" stroke-linecap="round"/>')
    o.append(f'<path class="rpm" d="{arc(cx, cy, r, a0, a1)}" fill="none" stroke="{color}" stroke-width="2.6" stroke-linecap="round"/>')
    ex, ey = cx + r * math.cos(math.radians(lo)), cy + r * math.sin(math.radians(lo))
    o.append(f'<g class="dot"><circle cx="{f(ex)}" cy="{f(ey)}" r="5.5" fill="{color}"/>'
             f'<circle cx="{f(ex)}" cy="{f(ey)}" r="2" fill="#fff" fill-opacity=".85"/></g>')
    return css, "".join(o)


def motif_protools(t: dict, color: str) -> tuple[str, str]:
    """四条已经改好名字的环境声轨道。"""
    rng = random.Random(77)
    names = ("AMB_街道_01", "AMB_街道_02", "AMB_室内_01", "AMB_室内_02")
    spans = ((0, 232), (18, 190), (0, 150), (64, 232))
    o, wave = [], []
    for i, (name, (a, b)) in enumerate(zip(names, spans)):
        y = 36 + i * 34
        o.append(panel(t, 770, y, 134, 26, 5))
        o.append(f'<rect x="770" y="{y}" width="3.5" height="26" rx="1.75" fill="{color}"/>')
        o.append(f'<text x="784" y="{y + 17.5}" fill="{t["soft"]}" font-family="{MONO}" font-size="12.5" '
                 f'letter-spacing=".2">{name}</text>')
        o.append(f'<rect x="{912 + a}" y="{y}" width="{b - a}" height="26" rx="5" fill="{t["ink"]}" fill-opacity=".06" '
                 f'stroke="{t["ink"]}" stroke-opacity=".22" stroke-width="1.2"/>')
        wave.append(bars(rng, 912 + a + 8, 912 + b - 6, y + 13, 8.5))
    o.append(f'<path d="{"".join(wave)}" stroke="{t["ink"]}" stroke-opacity=".5" stroke-width="1.8" stroke-linecap="round"/>')
    return "", "".join(o)


def motif_think3(t: dict, color: str) -> tuple[str, str]:
    """绕着同一个坑打转的脚印（缓慢转圈），和三省之后走出去的那条线。"""
    cx, cy, r = 902.0, 100.0, 62.0
    a = -50.0
    sx_, sy_ = cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
    tx, ty = -math.sin(math.radians(a)), math.cos(math.radians(a))   # 顺时针切线方向
    css = (f".loop{{transform-origin:{f(cx)}px {f(cy)}px;animation:loop 48s linear infinite}}"
           "@keyframes loop{to{transform:rotate(360deg)}}")
    o = [f'<circle class="loop" cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="none" stroke="{t["mute"]}" stroke-width="5" '
         f'stroke-linecap="round" stroke-dasharray="0.1 12.9"/>']
    o.append(f'<path d="M{f(cx - 22)} {f(cy + 3)}L{f(cx - 3)} {f(cy - 11)}L{f(cx + 22)} {f(cy - 3)}L{f(cx + 3)} {f(cy + 11)}Z" '
             f'fill="{t["ink"]}" fill-opacity=".1" stroke="{t["mute"]}" stroke-width="1.5" stroke-linejoin="round"/>')
    o.append(f'<path d="M{f(sx_)} {f(sy_)}C{f(sx_ + 46 * tx)} {f(sy_ + 46 * ty)} 1000 100 1040 100H1136" '
             f'fill="none" stroke="{color}" stroke-width="2.6" stroke-linecap="round"/>')
    ring = "#0d1117" if t["mode"] == "dark" else "#ffffff"
    for x in (1056, 1096):
        o.append(f'<circle cx="{x}" cy="100" r="6.5" fill="{ring}" stroke="{color}" stroke-width="2.4"/>')
    o.append(f'<circle cx="1136" cy="100" r="7" fill="{color}"/>')
    return css, "".join(o)


CARDS = (
    ("halcyon", "halcyon", "01", "SWIFT · MACOS", "Halcyon", "清晏 · macOS 菜单栏工具箱", motif_halcyon),
    ("protools-mcp", "protools", "02", "TYPESCRIPT · MCP", "ProTools-MCP", "给 Pro Tools 配一个 AI 助理", motif_protools),
    ("think3", "think3", "03", "PYTHON · AGENT SKILL", "think3", "吾日三省吾身 · 智能体的复盘与纠偏", motif_think3),
)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for mode, t in THEMES.items():
        (OUT / f"hero-{mode}.svg").write_text(hero(t) + "\n", encoding="utf-8")
        for slug, key, index, tag, name, sub, motif in CARDS:
            (OUT / f"card-{slug}-{mode}.svg").write_text(card(t, key, index, tag, name, sub, motif) + "\n", encoding="utf-8")
    for p in sorted(OUT.glob("*.svg")):
        print(f"{p.name}\t{p.stat().st_size} bytes")


if __name__ == "__main__":
    main()
