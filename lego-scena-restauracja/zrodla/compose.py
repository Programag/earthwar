#!/usr/bin/env python3
"""Turns rendered poses into the final 4:3 film frames: rounded-corner picture on black, warm grade,
vignette, grain, yellow subtitles under the picture, fade out. Usage: compose.py <frames_dir> <out_dir>"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
tl = json.load(open(sys.argv[3] if len(sys.argv) > 3 else 'film/timeline.json'))
FW, FH = 1440, 1080
PX, PY, PW, PH = 12, 140, 1416, 797
FONT = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', 57)
SUB = (240, 196, 34)

# rounded mask + vignette, computed once
mask = Image.new('L', (PW, PH), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, PW - 1, PH - 1], radius=34, fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(2.5))
yy, xx = np.mgrid[0:PH, 0:PW]
r = np.sqrt(((xx - PW / 2) / (PW / 2)) ** 2 + ((yy - PH / 2) / (PH / 2)) ** 2)
vign = np.clip(1.0 - 0.38 * np.clip(r - 0.55, 0, None) ** 1.6, 0, 1)[..., None]
rng = np.random.default_rng(7)

cache = {}
f0, f1 = tl['fade']
for i, k in enumerate(tl['frames']):
    t = i / tl['fps']
    frame = Image.new('RGB', (FW, FH), (0, 0, 0))
    if k >= 0:
        if k not in cache:
            cache.clear()
            im = Image.open(os.path.join(src, f'f_{k:04d}.jpg')).convert('RGB').resize((PW, PH), Image.LANCZOS)
            a = np.asarray(im).astype(np.float32) / 255
            if not os.environ.get('NOGRADE'):
                a = np.clip((a - 0.5) * 1.08 + 0.5, 0, 1)                    # a bit of contrast
                a = a * np.array([1.04, 1.0, 0.9]) + np.array([0.012, 0.004, 0])  # warm phone-camera grade
            cache[k] = a * vign
        # the same photo repeated (stop-motion hold) keeps the same sensor noise
        a = cache[k] + np.random.default_rng(k).normal(0, float(os.environ.get('GRAIN', 0.018)), (PH, PW, 1))
        fade = min(1.0, max(0.0, (f1 - t) / (f1 - f0)))
        pic = Image.fromarray((np.clip(a * fade, 0, 1) * 255).astype(np.uint8))
        frame.paste(pic, (PX, PY), mask)
    d = ImageDraw.Draw(frame)
    for s0, s1, text in tl['subs']:
        if s0 <= t < s1:
            alpha = min(1.0, (s1 - t) / 0.133) if s1 > 8 else 1.0      # last subtitle fades out
            colr = tuple(int(c * alpha) for c in SUB)
            lines = text.split('\n')
            y = 962 if len(lines) == 1 else 945
            for ln in lines:
                w = d.textlength(ln, font=FONT)
                d.text(((FW - w) / 2, y), ln, font=FONT, fill=colr)
                y += 50
    frame.save(os.path.join(dst, f'o_{i:04d}.png'))
print('composed', len(tl['frames']))
