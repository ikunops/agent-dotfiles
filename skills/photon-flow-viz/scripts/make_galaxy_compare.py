# -*- coding: utf-8 -*-
"""Side-by-side: the reference and the render, same width."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SK = r"C:\Users\31807\opencode-dotfiles\skills\photon-flow-viz\scripts"
REF = r"C:\Users\31807\.dsh\attachments\v1\objects\db\dbdc0bec3683ab6f214bfd525225390f6d5079f93cf2de5e6ab2f00837e36ad8"

W = 700
pad = 14
lh = 56

ref = Image.open(REF).convert("RGB")
mine = Image.open(os.path.join(SK, "_out", "galaxy_still.png")).convert("RGB")

ref = ref.resize((W, int(ref.height * W / ref.width)), Image.LANCZOS)
mine = mine.resize((W, int(mine.height * W / mine.width)), Image.LANCZOS)

Hh = max(ref.height, mine.height)
sheet = Image.new("RGB", (2 * W + 3 * pad, Hh + 2 * pad + lh), (10, 12, 16))
d = ImageDraw.Draw(sheet)
fb = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 17)
fs = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 12)

d.text((pad, pad), "REFERENCE", font=fb, fill=(150, 200, 235))
d.text((pad, pad + 24), "你给的目标效果", font=fs, fill=(110, 140, 160))
sheet.paste(ref, (pad, pad + lh))

x2 = pad + W + pad
d.text((x2, pad), "RENDER", font=fb, fill=(150, 200, 235))
_m = np.asarray(mine).astype(float)
H2, W2 = _m.shape[:2]
_core = _m[H2 // 2 - 30:H2 // 2 + 30, W2 // 2 - 30:W2 // 2 + 30]
_clip = (_core.max(2) > 245).mean() * 100
d.text((x2, pad + 24),
       "mean %.0f  /  RGB %.0f-%.0f-%.0f  /  core clipped %.0f%%"
       % (_m.mean(), _m[..., 0].mean(), _m[..., 1].mean(), _m[..., 2].mean(), _clip),
       font=fs, fill=(110, 140, 160))
sheet.paste(mine, (x2, pad + lh))

out = os.path.join(SK, "_out", "galaxy_compare.png")
sheet.save(out)
print("wrote", out, sheet.size)
