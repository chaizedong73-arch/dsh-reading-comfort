"""
从 DeepSeek Harness 的应用图标里抠出虎鲸,做成头像用的白色剪影 PNG。

输入: resources/icon.png  (1024x1024,白底圆角方块 + 深色虎鲸)
输出: logo.png            (透明底,白色虎鲸,居中,正方形)

用法: python make-avatar.py <icon.png> <输出logo.png>
"""
import sys
from PIL import Image, ImageOps, ImageChops, ImageFilter

src, dst = sys.argv[1], sys.argv[2]

im = Image.open(src).convert("RGBA")

# 1) 用亮度阈值把虎鲸从浅色底上分离出来
#    注意:RGBA 转 L 会丢掉 alpha,透明圆角会变成黑色被误判 —— 所以再乘一层原始 alpha
gray = im.convert("L")
r, g, b, a = im.split()
lum_mask = gray.point(lambda v: 255 if v < 190 else 0)
opaque = a.point(lambda v: 255 if v > 128 else 0)
alpha = ImageChops.multiply(lum_mask, opaque)

# 清掉边缘噪点
alpha = alpha.filter(ImageFilter.MedianFilter(5))

# 2) 裁到内容边界
bbox = alpha.getbbox()
print("bbox:", bbox)
alpha = alpha.crop(bbox)

# 3) 等比缩放进方形画布,留一点内边距
SIDE = 256
PAD = 0.06  # 6% 内边距
w, h = alpha.size
scale = min((SIDE * (1 - 2 * PAD)) / w, (SIDE * (1 - 2 * PAD)) / h)
nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
alpha = alpha.resize((nw, nh), Image.LANCZOS)

canvas = Image.new("L", (SIDE, SIDE), 0)
canvas.paste(alpha, ((SIDE - nw) // 2, (SIDE - nh) // 2))

# 4) 合成:白色虎鲸 + 上面这张 alpha
logo = Image.new("RGBA", (SIDE, SIDE), (255, 255, 255, 0))
logo.putalpha(canvas)

logo.save(dst, optimize=True)
print("saved:", dst, logo.size)

# 附带存一个深色的,方便以后做浅底版本
dark = Image.new("RGBA", (SIDE, SIDE), (29, 42, 25, 0))
dark.putalpha(canvas)
dark.save(dst.replace(".png", "-dark.png"), optimize=True)
print("saved:", dst.replace(".png", "-dark.png"))
