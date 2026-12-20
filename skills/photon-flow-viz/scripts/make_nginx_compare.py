# -*- coding: utf-8 -*-
"""Side-by-side: the original nginx diagram vs the cosmic rendering."""
import os

from PIL import Image, ImageDraw, ImageFont

OLD = r"C:\Users\31807\Documents\deepseek-harness\default-workspace\nginx-particle-viz\out\max-lifecycle\life-00.png"
NEW = r"C:\Users\31807\opencode-dotfiles\skills\photon-flow-viz\scripts\_out\nginx_cosmic_0.png"
OUT = r"C:\Users\31807\opencode-dotfiles\skills\photon-flow-viz\scripts\_out\nginx_cosmic_compare.png"

W = 780
pad = 14
lh = 58

a = Image.open(OLD).convert("RGB")
b = Image.open(NEW).convert("RGB")
a = a.resize((W, int(a.height * W / a.width)), Image.LANCZOS)
b = b.resize((W, int(b.height * W / b.width)), Image.LANCZOS)
Hh = max(a.height, b.height)

sheet = Image.new("RGB", (2 * W + 3 * pad, Hh + 2 * pad + lh), (10, 12, 16))
d = ImageDraw.Draw(sheet)
fb = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 16)
fs = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 12)

d.text((pad, pad), "DIAGRAM  (original)", font=fb, fill=(150, 200, 235))
d.text((pad, pad + 22), "标签、卡片、路径都清晰；没有氛围",
       font=fs, fill=(110, 140, 160))
sheet.paste(a, (pad, pad + lh))

x2 = pad + W + pad
d.text((x2, pad), "COSMIC  (starfield)", font=fb, fill=(150, 200, 235))
d.text((x2, pad + 22), "有纵深与光轨；核心附近可读性下降",
       font=fs, fill=(110, 140, 160))
sheet.paste(b, (x2, pad + lh))

sheet.save(OUT)
print("wrote", OUT, sheet.size)
