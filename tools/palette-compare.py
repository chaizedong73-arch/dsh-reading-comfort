"""渲染配色对比:WorkBuddy 实测值 / 旧版(太绿) / 新版(压饱和度)。"""
import colorsys
from PIL import Image, ImageDraw, ImageFont

OUT = r"C:\Users\chaizedong\OneDrive\ドキュメント\deepseek-harness\default-workspace\dsh-theming-study\evidence\palette-compare.png"

S = 2
FONT = r"C:\Windows\Fonts\msyh.ttc"
f_title = ImageFont.truetype(FONT, 15 * S)
f_label = ImageFont.truetype(FONT, 12 * S)
f_small = ImageFont.truetype(FONT, 10 * S)

INK = (28, 35, 30)
GRAY = (110, 120, 111)


def hsl(hexstr):
    h = hexstr.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hh, ll, ss = colorsys.rgb_to_hls(r, g, b)
    return round(hh * 360), round(ss * 100), round(ll * 100)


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

img.save(OUT)
print("saved:", OUT, img.size)

for title, sw in ROWS:
    print("\n" + title)
    for label, hexv in sw:
        print("   %-18s %s  H%3d S%2d%% L%2d%%" % (label, hexv, *hsl(hexv)))
