"""Face makeup texture in the style of painted stylised 3D game characters: solid eyeshadow over the
whole upper lid, thick dark lash line with a wing, thick tapered brows, blush strokes, freckles, soft lips.
Texture space: x in [-0.13, 0.13], z in [1.64, 1.94] of the ORIGINAL base head (front projection)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
S = 4096; OUT = 2048
X0, X1, Z0, Z1 = -0.13, 0.13, 1.64, 1.94
def px(x, z): return ((x - X0) / (X1 - X0) * S, (Z1 - z) / (Z1 - Z0) * S)
def bez(p0, p1, p2, p3, n=48):
    t = np.linspace(0, 1, n)[:, None]; P = [np.array(p, float) for p in (p0, p1, p2, p3)]
    return (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t ** 2 * P[2] + t ** 3 * P[3]
def P(pts): return [tuple(px(x, z)) for x, z in pts]
img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
def layer(): return Image.new('RGBA', (S, S), (0, 0, 0, 0))
def comp(l, blur=0):
    global img
    if blur: l = l.filter(ImageFilter.GaussianBlur(blur))
    img = Image.alpha_composite(img, l)
SHADOW = (40, 95, 150); SHADOW_HI = (95, 170, 205); LINER = (38, 18, 40); BROW = (45, 28, 60)
for s in (1, -1):
    X = lambda x: x * s
    lid = bez((X(0.031), 1.7855), (X(0.042), 1.7945), (X(0.066), 1.7950), (X(0.084), 1.7860))
    # eyeshadow: one solid shape over the whole upper lid, slightly winged, soft top edge
    top = bez((X(0.086), 1.7880), (X(0.074), 1.8130), (X(0.040), 1.8150), (X(0.028), 1.7900))
    l = layer(); ImageDraw.Draw(l).polygon(P(np.vstack([lid, top])), fill=(*SHADOW, 255)); comp(l, 10)
    hi = bez((X(0.040), 1.7990), (X(0.050), 1.8070), (X(0.064), 1.8070), (X(0.072), 1.7990))
    hi2 = bez((X(0.072), 1.7990), (X(0.062), 1.8020), (X(0.050), 1.8020), (X(0.040), 1.7990))
    l = layer(); ImageDraw.Draw(l).polygon(P(np.vstack([hi, hi2])), fill=(*SHADOW_HI, 200)); comp(l, 14)
    # thick lash line along the upper lid, thickest at the outer corner, with a short wing and lash flicks
    up = bez((X(0.030), 1.7870), (X(0.042), 1.7985), (X(0.068), 1.7995), (X(0.086), 1.7905))
    l = layer(); d = ImageDraw.Draw(l)
    d.polygon(P(np.vstack([lid, up[::-1]])), fill=(*LINER, 255))
    d.polygon(P([(X(0.084), 1.7860), (X(0.096), 1.7960), (X(0.086), 1.7905)]), fill=(*LINER, 255))
    for bx, bz, tx, tz in ((0.072, 1.7975, 0.080, 1.8050), (0.079, 1.7945, 0.089, 1.8005), (0.064, 1.7990, 0.069, 1.8065)):
        d.polygon(P([(X(bx - 0.002), bz), (X(tx), tz), (X(bx + 0.002), bz - 0.0005)]), fill=(*LINER, 255))
    comp(l, 2)
    # soft lower lash line on the outer half
    l = layer(); ImageDraw.Draw(l).line(P(bez((X(0.050), 1.7585), (X(0.064), 1.7580), (X(0.076), 1.7625), (X(0.083), 1.7705))), fill=(*LINER, 200), width=12); comp(l, 3)
    # thick tapered brow, slightly angled
    b1 = bez((X(0.024), 1.8235), (X(0.040), 1.8330), (X(0.066), 1.8345), (X(0.090), 1.8240))
    b2 = bez((X(0.090), 1.8240), (X(0.066), 1.8295), (X(0.040), 1.8270), (X(0.024), 1.8170))
    l = layer(); ImageDraw.Draw(l).polygon(P(np.vstack([b1, b2])), fill=(*BROW, 245)); comp(l, 3)
    # blush: soft round flush plus three short diagonal strokes
    l = layer(); a, b = px(X(0.070) - 0.020, 1.7560), px(X(0.070) + 0.020, 1.7380); ImageDraw.Draw(l).ellipse([min(a[0], b[0]), a[1], max(a[0], b[0]), b[1]], fill=(235, 120, 165, 120)); comp(l, 50)
    l = layer(); d = ImageDraw.Draw(l)
    for k in range(3):
        x0 = 0.062 + 0.007 * k
        d.line(P([(X(x0), 1.7500), (X(x0 - 0.004), 1.7440)]), fill=(225, 100, 150, 230), width=12)
    comp(l, 2)
    # freckles
    l = layer(); d = ImageDraw.Draw(l)
    for fx, fz in ((0.030, 1.7540), (0.038, 1.7505), (0.034, 1.7470)):
        a, b = px(X(fx) - 0.0012, fz + 0.0012), px(X(fx) + 0.0012, fz - 0.0012)
        d.ellipse([min(a[0], b[0]), a[1], max(a[0], b[0]), b[1]], fill=(90, 50, 90, 200))
    comp(l, 1.5)
# nose: soft shadow just under the tip (tip measured at z 1.735)
l = layer(); a, b = px(-0.006, 1.7330), px(0.006, 1.7285); ImageDraw.Draw(l).ellipse([a, b], fill=(110, 80, 150, 120)); comp(l, 8)
# lips centred on the modelled mouth slit (z 1.6977, x -0.019..0.019)
MZ = 1.6977; LIP = (175, 70, 120)
upl = bez((-0.0190, MZ), (-0.010, MZ + 0.0048), (-0.004, MZ + 0.0040), (0.0, MZ + 0.0026))
upr = bez((0.0, MZ + 0.0026), (0.004, MZ + 0.0040), (0.010, MZ + 0.0048), (0.0190, MZ))
low = bez((0.0190, MZ), (0.011, MZ - 0.0085), (-0.011, MZ - 0.0085), (-0.0190, MZ))
l = layer(); ImageDraw.Draw(l).polygon(P(np.vstack([upl, upr, low])), fill=(*LIP, 255)); comp(l, 3)
l = layer(); d = ImageDraw.Draw(l)
d.line(P(bez((-0.0195, MZ + 0.0004), (-0.007, MZ - 0.0006), (0.007, MZ - 0.0006), (0.0195, MZ + 0.0004))), fill=(80, 20, 55, 255), width=10)
a, b = px(-0.007, MZ - 0.0030), px(0.004, MZ - 0.0055); d.ellipse([a, b], fill=(255, 215, 235, 160))
comp(l, 2)
img.resize((OUT, OUT), Image.LANCZOS).save('face_tex.png')
prev = Image.alpha_composite(Image.new('RGBA', (OUT, OUT), (150, 140, 190, 255)), img.resize((OUT, OUT), Image.LANCZOS))
prev.crop((300, 700, 1750, 1900)).resize((725, 600)).save('face_tex_preview.png')
