"""从 WorkBuddy 的截图里采样关键区域的实际色值,用来逆向它的配色。"""
import sys
from collections import Counter
from PIL import Image

SRC = r"C:\Users\chaizedong\.dsh\attachments\v1\objects\4f\4fc89d2e04d4eca86acc739c5fbe5a249ac0774696c80638e929dc47782e5db8"

im = Image.open(SRC).convert("RGB")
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
