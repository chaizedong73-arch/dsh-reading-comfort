"""采样用户当前的 dsh 截图,对照 WorkBuddy 目标值,判断哪些改动落地了。

用法:
    python check-applied.py [--src 截图路径]

截图路径优先取 --src,其次环境变量 DSH_SCREENSHOT_PATH,
都没有时默认用当前目录下的 screenshot.png。
"""
import argparse
import os
from collections import Counter
from pathlib import Path

from PIL import Image

PREVIEW_W = 1694
DEFAULT_SRC_NAME = "screenshot.png"

TARGET = {
    "侧栏底": "#E4ECE5",
    "主区底": "#F5F8F5",
    "选中行": "#D5E5D6",
    "气泡":   "#E9F1E9",
    "输入框": "#FFFFFF",
}


def resolve_src(cli_value):
    """按 --src > $DSH_SCREENSHOT_PATH > ./screenshot.png 的顺序定位截图。"""
    if cli_value:
        return Path(cli_value).expanduser()
    env_value = os.environ.get("DSH_SCREENSHOT_PATH")
    if env_value:
        return Path(env_value).expanduser()
    return Path.cwd() / DEFAULT_SRC_NAME


def build_parser():
    parser = argparse.ArgumentParser(
        description="采样 dsh 截图,对照 WorkBuddy 目标色值判断改动是否落地。")
    parser.add_argument(
        "--src",
        help="截图文件路径 (默认: $DSH_SCREENSHOT_PATH 或 ./screenshot.png)")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    src = resolve_src(args.src)

    im = Image.open(src).convert("RGB")
    W, H = im.size
    S = W / PREVIEW_W
    print("原图", W, H, " 缩放", round(S, 4))

    def bx(x0, y0, x1, y1):
        return (int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S))

    def dom(nm, box, top=2):
        c = im.crop(bx(*box))
        cnt = Counter(list(c.getdata()))
        t = sum(cnt.values())
        print("  %-24s %s" % (nm, " | ".join(
            "#%02X%02X%02X %.0f%%" % (x[0], x[1], x[2], 100.0 * n / t) for x, n in cnt.most_common(top))))

    print("\n===== 实测 vs WorkBuddy 目标 =====")
    dom("侧栏底(下方空白)", (150, 720, 300, 780))
    dom("侧栏底(顶部区域)", (150, 250, 300, 300))
    dom("选中行 pill", (60, 380, 300, 402))
    dom("未选中行底", (60, 450, 300, 470))
    dom("主区底(标题右侧)", (1300, 100, 1600, 160))
    dom("主区底(正文空白)", (1400, 560, 1650, 620))
    dom("输入框卡片", (900, 890, 1400, 940))
    dom("输入卡上方", (700, 800, 1400, 830))

    print("\nWorkBuddy 目标值:", " ".join("%s=%s" % (k, v) for k, v in TARGET.items()))


if __name__ == "__main__":
    main()
