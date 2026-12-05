"""第二轮:精确量圆角、选中态、行高、字号。

用法:
    python workbuddy-spec2.py [--src 截图路径]

截图路径优先取 --src,其次环境变量 DSH_WORKBUDDY_SCREENSHOT,
都没有时默认用当前目录下的 workbuddy.png。
"""
import argparse
import os
from collections import Counter
from pathlib import Path

from PIL import Image

PREVIEW_W = 1708
DEFAULT_SRC_NAME = "workbuddy.png"


def resolve_src(cli_value):
    """按 --src > $DSH_WORKBUDDY_SCREENSHOT > ./workbuddy.png 的顺序定位截图。"""
    if cli_value:
        return Path(cli_value).expanduser()
    env_value = os.environ.get("DSH_WORKBUDDY_SCREENSHOT")
    if env_value:
        return Path(env_value).expanduser()
    return Path.cwd() / DEFAULT_SRC_NAME


def build_parser():
    parser = argparse.ArgumentParser(
        description="精确测量 WorkBuddy 截图的圆角、选中态、行高与字号。")
    parser.add_argument(
        "--src",
        help="截图文件路径 (默认: $DSH_WORKBUDDY_SCREENSHOT 或 ./workbuddy.png)")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    src = resolve_src(args.src)

    im = Image.open(src).convert("RGB")
    W, H = im.size
    S = W / PREVIEW_W

    def box(x0, y0, x1, y1):
        return (int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S))

    def near(p, target, tol):
        return abs(p[0] - target[0]) + abs(p[1] - target[1]) + abs(p[2] - target[2]) <= tol

    def measure(name, x0, y0, x1, y1, target, tol=10):
        """找出接近 target 颜色的连通块 bbox,并估左上圆角"""
        a, b, c, d = box(x0, y0, x1, y1)
        w, h = c - a, d - b
        px = im.load()
        rows = {}
        for yy in range(h):
            xs = [xx for xx in range(w) if near(px[a + xx, b + yy], target, tol)]
            if xs:
                rows[yy] = (min(xs), max(xs))
        if not rows:
            print(f"  {name}: 未找到目标色")
            return
        ys = sorted(rows)
        top, bot = ys[0], ys[-1]
        left = min(v[0] for v in rows.values())
        right = max(v[1] for v in rows.values())
        r = None
        for dy in range(1, min(80, bot - top)):
            if rows.get(top + dy) and rows[top + dy][0] - left <= 0:
                r = dy
                break
        print(f"  {name}: 宽 {(right-left+1)/S:.0f}px 高 {(bot-top+1)/S:.0f}px "
              f"圆角≈{(r/S if r else 0):.0f}px")

    print("===== 圆角精确测量 =====")
    measure("用户气泡 (#E9F1E9)", 560, 120, 1700, 235, (0xE9, 0xF1, 0xE9), 12)
    measure("输入框卡片 (#FFFFFF)", 540, 800, 1500, 975, (255, 255, 255), 6)
    measure("附件卡片 (#E9F1E9)", 550, 585, 1465, 665, (0xE9, 0xF1, 0xE9), 12)

    print("\n===== 侧栏选中态 =====")
    a, b, c, d = box(20, 595, 330, 640)
    crop = im.crop((a, b, c, d))
    cnt = Counter(list(crop.getdata()))
    for col, n in cnt.most_common(6):
        print("   #%02X%02X%02X  %5.1f%%" % (col[0], col[1], col[2], 100.0 * n / sum(cnt.values())))

    print("\n===== 导航项间距(找每行的文字带) =====")
    a, b, c, d = box(15, 100, 340, 800)
    crop = im.crop((a, b, c, d)).convert("L")
    w, h = crop.size
    dark_rows = []
    for y in range(h):
        n = sum(1 for x in range(w) if crop.getpixel((x, y)) < 120)
        dark_rows.append(n)
    # 找连续的有文字行段
    bands, start = [], None
    for y, n in enumerate(dark_rows):
        if n > 3 and start is None:
            start = y
        elif n <= 3 and start is not None:
            if y - start > 4:
                bands.append((start, y))
            start = None
    print("   文字带(预览px):", [f"{s/S+b/S:.0f}~{e/S+b/S:.0f}" for s, e in bands[:14]])
    if len(bands) > 1:
        centers = [((s + e) / 2) / S + (b / S) for s, e in bands]
        gaps = [round(centers[i+1] - centers[i]) for i in range(len(centers) - 1)]
        print("   相邻行中心间距:", gaps[:12])

    print("\n===== 字号估算(字高 ≈ 字号) =====")

    def text_height(name, x0, y0, x1, y1, thr=120):
        a, b, c, d = box(x0, y0, x1, y1)
        crop = im.crop((a, b, c, d)).convert("L")
        w, h = crop.size
        ys = [y for y in range(h) if any(crop.getpixel((x, y)) < thr for x in range(w))]
        if ys:
            print(f"  {name}: 字高 ≈ {(max(ys)-min(ys)+1)/S:.0f}px")

    text_height("侧栏导航项", 55, 115, 160, 145)
    text_height("侧栏分组标题", 20, 385, 95, 402)
    text_height("主区大标题", 375, 55, 560, 95)
    text_height("回答正文行", 570, 360, 1400, 390)
    text_height("完成时间", 570, 315, 660, 342)
    text_height("输入框占位", 575, 832, 790, 860)


if __name__ == "__main__":
    main()
