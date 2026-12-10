#!/usr/bin/env python3
"""生成个人主页 README 用的 SVG 素材（明、暗各一份）。

用法：python3 tools/build_assets.py
输出：assets/hero-{light,dark}.svg、assets/card-<项目>-{light,dark}.svg

只用系统字体，不引用外部资源。改文案或配色后重新运行即可。
"""
from __future__ import annotations

import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets"

SANS = ("-apple-system,BlinkMacSystemFont,'SF Pro Display','PingFang SC','Hiragino Sans GB',"
        "'Noto Sans CJK SC','Microsoft YaHei','Segoe UI',Helvetica,Arial,sans-serif")
MONO = "'SF Mono',ui-monospace,Menlo,Consolas,'Liberation Mono','PingFang SC','Microsoft YaHei',monospace"

# 墨、纸、金：与 Halcyon 图标、ProTools-MCP 封面、think3 头图同一组颜色。
THEMES = {
    "dark": dict(bg="#131416", panel="#1b1c1f", edge="#2b2c31", ink="#ecebe6",
                 soft="#a8a7a1", dim="#8f8e88", mute="#73726d", gold="#d8b061", pit="#0b0c0d"),
    "light": dict(bg="#f4f2ec", panel="#eae7de", edge="#d7d3c7", ink="#1b1c1f",
                  soft="#5d5c57", dim="#74726c", mute="#8a8881", gold="#a37a1c", pit="#dcd8cc"),
}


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
        # 缓慢起伏的包络 + 逐条抖动，看起来像对白与环境声，而不是噪声。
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

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'role="img" aria-labelledby="t d">'
         '<title id="t">Serein Zhang — 一只影视人，也写工具。</title>'
         '<desc id="d">一条剪辑时间线：画面轨、声音轨，以及第三条轨道上的三个片段 '
         'Halcyon、ProTools-MCP、think3。播放头循环扫过十秒，时间码从 01:00:00:00 开始计数。'
         '图形仅为示意。</desc>']

    o.append(
        "<style>"
        ".ph{animation:ph 10s linear infinite}"
        ".sec{animation:sec 10s steps(10,end) infinite}"
        ".fr{animation:fr 1s steps(24,end) infinite}"
        f"@keyframes ph{{to{{transform:translateX({f(X1 - X0)}px)}}}}"
        "@keyframes sec{to{transform:translateY(-480px)}}"
        "@keyframes fr{to{transform:translateY(-1152px)}}"
        "@media (prefers-reduced-motion:reduce){.ph,.sec,.fr{animation:none}"
        f".ph{{transform:translateX({f(4.2 * PPS)}px)}}}}"
        "</style>")

    o.append(f'<rect width="{W}" height="{H}" rx="20" fill="{t["bg"]}"/>')

    # 名字与一句话
    o.append(f'<text x="62" y="124" fill="{t["ink"]}" font-family="{SANS}" font-size="78" '
             f'font-weight="700" letter-spacing="-2.4">Serein Zhang</text>')
    o.append(f'<text x="66" y="176" fill="{t["ink"]}" font-family="{SANS}" font-size="27" '
             f'font-weight="500" letter-spacing=".5">一只影视人，也写工具。</text>')
    o.append(f'<text x="66" y="210" fill="{t["dim"]}" font-family="{SANS}" font-size="17" '
             f'letter-spacing=".2">Film by trade. Tools for macOS, Pro Tools and AI agents.</text>')

    # 时间码计数器：每个字符占一格，换字体也不会错位。
    CELL, CX0, CY = 22, 1136 - 11 * 22, 112
    o.append('<defs>'
             f'<clipPath id="cs"><rect x="{CX0 + 7 * CELL}" y="{CY - 36}" width="{CELL}" height="46"/></clipPath>'
             f'<clipPath id="cf"><rect x="{CX0 + 9 * CELL}" y="{CY - 36}" width="{2 * CELL}" height="46"/></clipPath>'
             '</defs>')
    o.append(f'<g fill="{t["soft"]}" font-family="{MONO}" font-size="34" text-anchor="middle">')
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
    o.append(f'<text x="1136" y="142" fill="{t["mute"]}" font-family="{MONO}" font-size="12.5" '
             f'letter-spacing="2.2" text-anchor="end">23.976 FPS · LOOP</text>')

    # 标尺
    ticks = []
    for i in range(SECONDS * 2 + 1):
        x = sx(i / 2)
        ticks.append(f"M{f(x)} {256 - (7 if i % 2 == 0 else 4)}V256")
    o.append(f'<path d="M{f(X0)} 256H{f(X1)}{"".join(ticks)}" fill="none" stroke="{t["edge"]}" stroke-width="1.4"/>')
    o.append(f'<g fill="{t["mute"]}" font-family="{MONO}" font-size="11.5" letter-spacing=".4">')
    for s in range(0, SECONDS, 2):
        o.append(f'<text x="{f(sx(s) + 5)}" y="240">01:00:{s:02d}:00</text>')
    o.append('</g>')

    # 轨道名
    o.append(f'<g fill="{t["mute"]}" font-family="{MONO}" font-size="13" letter-spacing="1">')
    for name, y in zip(("V1", "A1", "T1"), TRACKS_Y):
        o.append(f'<text x="66" y="{y + TRACK_H / 2 + 4.5:.1f}">{name}</text>')
    o.append('</g>')
    for y in TRACKS_Y:
        o.append(f'<rect x="{f(X0)}" y="{y}" width="{f(X1 - X0)}" height="{TRACK_H}" rx="6" fill="{t["panel"]}"/>')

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

    # T1：三个项目
    y = TRACKS_Y[2]
    clips = (("Halcyon", 0.5, 2.9), ("ProTools-MCP", 3.5, 6.7), ("think3", 7.3, 9.3))
    for name, a, b in clips:
        o.append(f'<rect x="{f(sx(a))}" y="{y + 2}" width="{f(sx(b) - sx(a))}" height="{TRACK_H - 4}" rx="4.5" '
                 f'fill="{t["gold"]}" fill-opacity=".16" stroke="{t["gold"]}" stroke-width="1.4"/>')
        o.append(f'<text x="{f(sx(a) + 12)}" y="{y + TRACK_H / 2 + 5:.1f}" fill="{t["ink"]}" font-family="{SANS}" '
                 f'font-size="15" font-weight="600" letter-spacing=".2">{name}</text>')

    # 播放头
    o.append(f'<g class="ph"><path d="M{f(X0)} 252V{TRACKS_Y[2] + TRACK_H + 8}" stroke="{t["gold"]}" stroke-width="1.6"/>'
             f'<path d="M{f(X0 - 5.5)} 246h11v6l-5.5 6.5l-5.5 -6.5z" fill="{t["gold"]}"/></g>')

    o.append('</svg>')
    return "".join(o)


# ---------------------------------------------------------------- 项目条

def card(t: dict, index: str, tag: str, name: str, sub: str, motif: str) -> str:
    W, H = 1200, 200
    return "".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="{name} — {sub}">',
        f'<rect width="{W}" height="{H}" rx="18" fill="{t["bg"]}"/>',
        f'<text x="58" y="58" font-family="{MONO}" font-size="14.5" letter-spacing="2.4">'
        f'<tspan fill="{t["gold"]}">{index}</tspan><tspan fill="{t["dim"]}" dx="14">{tag}</tspan></text>',
        f'<text x="55" y="120" fill="{t["ink"]}" font-family="{SANS}" font-size="52" font-weight="700" '
        f'letter-spacing="-1.4">{name}</text>',
        f'<text x="58" y="160" fill="{t["soft"]}" font-family="{SANS}" font-size="21" letter-spacing=".4">{sub}</text>',
        motif,
        '</svg>',
    ])


def motif_halcyon(t: dict) -> str:
    """折扇（Halcyon 图标）外加一圈转速表。"""
    cx, cy, a0, a1 = 968.0, 176.0, -156.0, -24.0
    n, gap = 5, 3.4
    span = (a1 - a0 - gap * (n - 1)) / n
    o = [f'<g fill="{t["ink"]}">']
    for i in range(n):
        s = a0 + i * (span + gap)
        o.append(f'<path d="{sector(cx, cy, 24, 122, s, s + span)}"/>')
    o.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="8.5"/></g>')
    o.append(f'<path d="{arc(cx, cy, 140, a0, a1)}" fill="none" stroke="{t["edge"]}" stroke-width="2.4" stroke-linecap="round"/>')
    o.append(f'<path d="{arc(cx, cy, 140, a0, -74)}" fill="none" stroke="{t["gold"]}" stroke-width="2.4" stroke-linecap="round"/>')
    ex, ey = cx + 140 * math.cos(math.radians(-74)), cy + 140 * math.sin(math.radians(-74))
    o.append(f'<circle cx="{f(ex)}" cy="{f(ey)}" r="5.5" fill="{t["gold"]}" stroke="{t["bg"]}" stroke-width="2.5"/>')
    return "".join(o)


def motif_protools(t: dict) -> str:
    """四条已经改好名字的环境声轨道。"""
    rng = random.Random(77)
    names = ("AMB_街道_01", "AMB_街道_02", "AMB_室内_01", "AMB_室内_02")
    spans = ((0, 232), (18, 190), (0, 150), (64, 232))
    o, wave = [], []
    for i, (name, (a, b)) in enumerate(zip(names, spans)):
        y = 36 + i * 34
        o.append(f'<rect x="770" y="{y}" width="134" height="26" rx="5" fill="{t["panel"]}"/>')
        o.append(f'<rect x="770" y="{y}" width="3.5" height="26" rx="1.75" fill="{t["gold"]}"/>')
        o.append(f'<text x="784" y="{y + 17.5}" fill="{t["soft"]}" font-family="{MONO}" font-size="12.5" '
                 f'letter-spacing=".2">{name}</text>')
        o.append(f'<rect x="{912 + a}" y="{y}" width="{b - a}" height="26" rx="5" fill="{t["ink"]}" fill-opacity=".06" '
                 f'stroke="{t["ink"]}" stroke-opacity=".22" stroke-width="1.2"/>')
        wave.append(bars(rng, 912 + a + 8, 912 + b - 6, y + 13, 8.5))
    o.append(f'<path d="{"".join(wave)}" stroke="{t["ink"]}" stroke-opacity=".5" stroke-width="1.8" stroke-linecap="round"/>')
    return "".join(o)


def motif_think3(t: dict) -> str:
    """绕着同一个坑打转的脚印，和三省之后走出去的那条线。"""
    cx, cy, r = 902.0, 100.0, 62.0
    a = -50.0
    sx_, sy_ = cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
    tx, ty = -math.sin(math.radians(a)), math.cos(math.radians(a))   # 顺时针切线方向
    o = [f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="none" stroke="{t["mute"]}" stroke-width="5" '
         f'stroke-linecap="round" stroke-dasharray="0.1 12.9"/>']
    o.append(f'<path d="M{f(cx - 22)} {f(cy + 3)}L{f(cx - 3)} {f(cy - 11)}L{f(cx + 22)} {f(cy - 3)}L{f(cx + 3)} {f(cy + 11)}Z" '
             f'fill="{t["pit"]}" stroke="{t["mute"]}" stroke-width="1.5" stroke-linejoin="round"/>')
    o.append(f'<path d="M{f(sx_)} {f(sy_)}C{f(sx_ + 46 * tx)} {f(sy_ + 46 * ty)} 1000 100 1040 100H1136" '
             f'fill="none" stroke="{t["gold"]}" stroke-width="2.6" stroke-linecap="round"/>')
    for x in (1056, 1096):
        o.append(f'<circle cx="{x}" cy="100" r="6.5" fill="{t["bg"]}" stroke="{t["gold"]}" stroke-width="2.4"/>')
    o.append(f'<circle cx="1136" cy="100" r="7" fill="{t["gold"]}"/>')
    return "".join(o)


CARDS = (
    ("halcyon", "01", "SWIFT · MACOS", "Halcyon", "清晏 · macOS 菜单栏工具箱", motif_halcyon),
    ("protools-mcp", "02", "TYPESCRIPT · MCP", "ProTools-MCP", "给 Pro Tools 配一个 AI 助理", motif_protools),
    ("think3", "03", "PYTHON · AGENT SKILL", "think3", "吾日三省吾身 · 智能体的复盘与纠偏", motif_think3),
)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for mode, t in THEMES.items():
        (OUT / f"hero-{mode}.svg").write_text(hero(t) + "\n", encoding="utf-8")
        for slug, index, tag, name, sub, motif in CARDS:
            (OUT / f"card-{slug}-{mode}.svg").write_text(card(t, index, tag, name, sub, motif(t)) + "\n", encoding="utf-8")
    for p in sorted(OUT.glob("*.svg")):
        print(f"{p.name}\t{p.stat().st_size} bytes")


if __name__ == "__main__":
    main()
