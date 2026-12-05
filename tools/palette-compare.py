"""渲染配色对比:WorkBuddy 实测值 / 旧版(太绿) / 新版(压饱和度)。

用法:
    python palette-compare.py [--out 输出png]

输出路径优先取 --out,其次环境变量 DSH_PALETTE_OUT,
都没有时默认输出到当前目录下的 palette-compare.png。
Windows 字体缺失时自动退回 Pillow 内置字体,非 Windows 也能跑。
"""
import argparse
import colorsys
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

S = 2
OUT_NAME = "palette-compare.png"
FONT_CANDIDATES = ("msyh.ttc", "msyhbd.ttc", "simhei.ttf", "segoeui.ttf")

INK = (28, 35, 30)
GRAY = (110, 120, 111)

ROWS = [
    ("WorkBuddy 实测(截图采样)", [
        ("主区 #F5F8F5", "#F5F8F5"),
        ("侧栏 #E4ECE5", "#E4ECE5"),
        ("气泡 #E9F1E9", "#E9F1E9"),
        ("pill #D5E5D6", "#D5E5D6"),
    ]),
    ("旧版 —— 太绿(饱和度 32~47%)", [
        ("主区 #F4F9F0", "#F4F9F0"),
        ("侧栏 #E3EEDE", "#E3EEDE"),
        ("气泡 #D5E8CD", "#D5E8CD"),
        ("表头 #E1EFD9", "#E1EFD9"),
    ]),
    ("新版 —— 压到 15~27%", [
        ("主区 #F5F8F5", "#F5F8F5"),
        ("侧栏 #E7EFE8", "#E7EFE8"),
        ("气泡 #E9F1E9", "#E9F1E9"),
        ("表头 #E8F0E7", "#E8F0E7"),
    ]),
]

BLOCKS = [
    ("主区", "#F5F8F5"),
    ("侧栏", "#E7EFE8"),
    ("气泡", "#E9F1E9"),
    ("行内码", "#E6EFEC"),
    ("代码块", "#EEF4F6"),
    ("表头", "#E8F0E7"),
    ("表格底", "#F5F9F2"),
    ("引用块", "#F4F6EC"),
    ("通用块", "#EEF5EF"),
]


def resolve_out(cli_value):
    """按 --out > $DSH_PALETTE_OUT > ./palette-compare.png 的顺序定位输出。"""
    if cli_value:
        return Path(cli_value).expanduser()
    env_value = os.environ.get("DSH_PALETTE_OUT")
    if env_value:
        return Path(env_value).expanduser()
    return Path.cwd() / OUT_NAME


def load_font(size):
    """优先用 Windows 中文字体;找不到就退回 Pillow 内置字体。"""
    fonts_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    for name in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(str(fonts_dir / name), size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # 老版本 Pillow 不支持 size 参数
        return ImageFont.load_default()


def build_parser():
    parser = argparse.ArgumentParser(
        description="渲染 WorkBuddy 实测值 / 旧版 / 新版的配色对比图。")
    parser.add_argument(
        "--out",
        help="输出 PNG 路径 (默认: $DSH_PALETTE_OUT 或 ./palette-compare.png)")
    return parser


def hsl(hexstr):
    h = hexstr.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hh, ll, ss = colorsys.rgb_to_hls(r, g, b)
    return round(hh * 360), round(ss * 100), round(ll * 100)


def main(argv=None):
    args = build_parser().parse_args(argv)
    out_path = resolve_out(args.out)

    f_title = load_font(15 * S)
    f_label = load_font(12 * S)
    f_small = load_font(10 * S)

    W, H = 1240 * S, 640 * S
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)

    y = 24 * S
    for title, swatches in ROWS:
        d.text((28 * S, y), title, font=f_title, fill=INK)
        y += 26 * S
        x = 28 * S
        for label, hexv in swatches:
            bw, bh = 270 * S, 74 * S
            d.rounded_rectangle((x, y, x + bw, y + bh), radius=8 * S, fill=hexv, outline=(210, 216, 212), width=1 * S)
            h, s, l = hsl(hexv)
            d.text((x + 10 * S, y + bh + 6 * S), label, font=f_label, fill=INK)
            d.text((x + 10 * S, y + bh + 22 * S), f"H{h}  S{s}%  L{l}%", font=f_small, fill=GRAY)
            x += bw + 22 * S
        y += 74 * S + 52 * S

    # ---- 分隔 ----
    y += 6 * S
    d.line((28 * S, y, W - 28 * S, y), fill=(220, 226, 222), width=1 * S)
    y += 22 * S

    d.text((28 * S, y), "新版各区块并排 —— 看还分不分得开", font=f_title, fill=INK)
    y += 30 * S
    x = 28 * S
    for label, hexv in BLOCKS:
        bw, bh = 128 * S, 96 * S
        d.rounded_rectangle((x, y, x + bw, y + bh), radius=8 * S, fill=hexv, outline=(214, 220, 216), width=1 * S)
        h, s, l = hsl(hexv)
        d.text((x + 8 * S, y + bh + 6 * S), label, font=f_label, fill=INK)
        d.text((x + 8 * S, y + bh + 22 * S), f"S{s}%", font=f_small, fill=GRAY)
        x += bw + 12 * S

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    print("saved:", out_path, img.size)

    for title, sw in ROWS:
        print("\n" + title)
        for label, hexv in sw:
            print("   %-18s %s  H%3d S%2d%% L%2d%%" % (label, hexv, *hsl(hexv)))


if __name__ == "__main__":
    main()
