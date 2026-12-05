"""
从 WorkBuddy 全屏截图里逆向设计规格:颜色、圆角、间距。
坐标用预览尺寸(1708x1006),脚本内部换算到原图。

用法:
    python workbuddy-spec.py [--src 截图路径]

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
        description="从 WorkBuddy 全屏截图逆向颜色、圆角与间距规格。")
    parser.add_argument(
        "--src",
        help="截图文件路径 (默认: $DSH_WORKBUDDY_SCREENSHOT 或 ./workbuddy.png)")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    src = resolve_src(args.src)

    im = Image.open(src).convert("RGB")
    W, H = im.size
    SCALE = W / PREVIEW_W
    print("原图:", W, H, " 缩放系数:", round(SCALE, 4))

    def box(x0, y0, x1, y1):
        return (int(x0 * SCALE), int(y0 * SCALE), int(x1 * SCALE), int(y1 * SCALE))

    def dominant(name, x0, y0, x1, y1, top=2):
        a, b, c, d = box(x0, y0, x1, y1)
        crop = im.crop((a, b, c, d))
        counts = Counter(list(crop.getdata()))
        total = sum(counts.values())
        out = " | ".join("#%02X%02X%02X %.0f%%" % (col[0], col[1], col[2], 100.0 * n / total)
                         for col, n in counts.most_common(top))
        print(f"  {name:<24} {out}")

    def darkest(name, x0, y0, x1, y1):
        a, b, c, d = box(x0, y0, x1, y1)
        crop = im.crop((a, b, c, d))
        px = list(crop.getdata())
        p = min(px, key=lambda t: t[0] + t[1] + t[2])
        print(f"  {name:<24} #%02X%02X%02X  (最暗像素 = 文字色)" % p)

    def measure_round(name, x0, y0, x1, y1, tol=14):
        """在区域内找出非背景色的连通块,量 bbox 和左上角圆角半径"""
        a, b, c, d = box(x0, y0, x1, y1)
        crop = im.crop((a, b, c, d)).convert("RGB")
        w, h = crop.size
        bg = Counter(list(crop.getdata())).most_common(1)[0][0]

        def is_fg(p):
            return abs(p[0]-bg[0]) + abs(p[1]-bg[1]) + abs(p[2]-bg[2]) > tol

        xs, ys = [], []
        for y in range(h):
            for x in range(w):
                if is_fg(crop.getpixel((x, y))):
                    xs.append(x); ys.append(y)
        if not xs:
            print(f"  {name}: 没找到前景")
            return
        left, right, top, bot = min(xs), max(xs), min(ys), max(ys)

        # 左上角:从 bbox 顶行开始,看第一行前景从多少像素处开始
        radius = None
        for dy in range(0, min(60, bot - top)):
            row = [x for x in range(left, right + 1) if is_fg(crop.getpixel((x, top + dy)))]
            if row:
                inset = row[0] - left
                if dy > 0 and inset == 0:
                    radius = dy
                    break
        r_preview = radius / SCALE if radius else None
        print(f"  {name}")
        print(f"      尺寸(预览px): 宽 {(right-left+1)/SCALE:.0f}  高 {(bot-top+1)/SCALE:.0f}")
        print(f"      圆角半径(预览px): {r_preview:.0f}" if r_preview else "      圆角: 未测出")

    print("\n===== A. 侧栏 =====")
    dominant("侧栏底(空白处)", 120, 440, 300, 480)
    dominant("侧栏底(更下方)", 150, 800, 320, 860)
    dominant("选中项底", 60, 604, 300, 626)
    darkest("导航文字", 55, 120, 100, 140)
    darkest("分组标题", 30, 386, 90, 400)
    darkest("任务标题文字", 20, 605, 200, 626)
    darkest("时间戳(6分钟前)", 265, 605, 320, 626)

    print("\n===== B. 主区 =====")
    dominant("主区底", 900, 40, 1400, 80)
    dominant("顶部标题栏底", 400, 55, 700, 95)
    darkest("顶部标题文字", 380, 60, 560, 90)
    dominant("用户气泡", 700, 150, 1600, 200)
    dominant("附件卡片底", 620, 600, 1440, 640)
    dominant("输入框底", 700, 830, 1400, 900)
    darkest("输入框占位文字", 575, 835, 800, 858)
    darkest("回答正文", 570, 365, 1400, 385)
    darkest("完成时间文字", 570, 318, 700, 340)

    print("\n===== C. 几何测量 =====")
    measure_round("用户气泡", 560, 120, 1700, 230)
    measure_round("输入框卡片", 540, 800, 1500, 970)
    measure_round("附件卡片", 550, 590, 1460, 660)


if __name__ == "__main__":
    main()
