"""采样用户当前的 dsh 截图,对照 WorkBuddy 目标值,判断哪些改动落地了。"""
from collections import Counter
from PIL import Image

SRC = r"C:\Users\chaizedong\.dsh\attachments\v1\objects\c9\c9d57556c0671ef6c04744ad232a8a649523151485788c483859203d027868bb"
PREVIEW_W = 1694
im = Image.open(SRC).convert("RGB")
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


TARGET = {
    "侧栏底": "#E4ECE5",
    "主区底": "#F5F8F5",
    "选中行": "#D5E5D6",
    "气泡":   "#E9F1E9",
    "输入框": "#FFFFFF",
}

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
