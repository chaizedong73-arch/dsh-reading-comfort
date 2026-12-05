"""从 WorkBuddy 的截图里采样关键区域的实际色值,用来逆向它的配色。

用法:
    python sample-workbuddy.py [--src 截图路径]

截图路径优先取 --src,其次环境变量 DSH_WORKBUDDY_SCREENSHOT,
都没有时默认用当前目录下的 workbuddy.png。
"""
import argparse
import os
from collections import Counter
from pathlib import Path

from PIL import Image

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
        description="采样 WorkBuddy 截图的关键区域色值,用于逆向配色。")
    parser.add_argument(
        "--src",
        help="截图文件路径 (默认: $DSH_WORKBUDDY_SCREENSHOT 或 ./workbuddy.png)")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    src = resolve_src(args.src)

    im = Image.open(src).convert("RGB")
    W, H = im.size
    print("image size:", W, H)

    # 预览是 1708x1006,原图按比例换算
    SCALE = W / 1708.0

    def px(x, y):
        """把预览坐标换算到原图坐标"""
        return int(x * SCALE), int(y * SCALE)

    def sample(name, x0, y0, x1, y1, top=3):
        """取区域内出现最多的几种颜色"""
        a, b = px(x0, y0)
        c, d = px(x1, y1)
        crop = im.crop((a, b, c, d))
        counts = Counter(crop.getdata())
        total = sum(counts.values())
        print(f"\n--- {name}  ({crop.size[0]}x{crop.size[1]}) ---")
        for color, n in counts.most_common(top):
            print("   #%02X%02X%02X   %5.1f%%" % (color[0], color[1], color[2], 100.0 * n / total))

    def point(name, x, y):
        a, b = px(x, y)
        c = im.getpixel((a, b))
        print(f"\n--- {name} @({x},{y}) ---\n   #%02X%02X%02X" % c)

    sample("侧栏背景",            120, 690, 330, 770)
    sample("主区背景(顶部空白)",  900, 40, 1400, 80)
    sample("主区背景(右边缘)",   1640, 400, 1700, 520)
    sample("用户消息气泡",        700, 150, 1600, 200)
    sample("侧栏选中项",           60, 604, 300, 626)
    sample("品牌 pill(发现应用)", 215, 62, 300, 78)
    sample("输入框底",            700, 940, 1400, 980)
    sample("答案区背景",          700, 340, 1400, 370)
    sample("产物卡片底",          620, 600, 1440, 640)
    point("正文文字",             1120, 155)


if __name__ == "__main__":
    main()
