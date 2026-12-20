import cv2, numpy as np
def face_eyes(im):
    """Largest yellow face blob + two eye dots (same detector as for the reference)."""
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    h, s, v = [hsv[..., i].astype(int) for i in range(3)]
    H, W = h.shape
    skin = ((h >= 14) & (h <= 30) & (s >= 150) & (v >= 100)).astype(np.uint8)
    skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    nlab, lab, st, cen = cv2.connectedComponentsWithStats(skin)
    face = None
    for a, i in sorted([(st[i, 4], i) for i in range(1, nlab)], reverse=True):
        x, y, w, hh, _ = st[i]
        if 0.6 < w / max(hh, 1) < 1.8 and cen[i][1] < H * 0.7 and a > 8000 * (W * H) / (944 * 530):
            face = i; break
    if face is None: return None
    fx, fy, fw, fh, _ = st[face]
    sub = (lab[fy:fy + fh, fx:fx + fw] != face).astype(np.uint8)
    dark = (v[fy:fy + fh, fx:fx + fw] < 90).astype(np.uint8) & sub
    k, l2, s2, c2 = cv2.connectedComponentsWithStats(dark)
    cand = []
    for j in range(1, k):
        x, y, w, hh, a = s2[j]
        if 15 < a < 1500 and 0.45 < w / max(hh, 1) < 2.2 and y + hh < fh * 0.75 and x > 2 and x + w < fw - 2 and y > 2 and a / (w * hh) > 0.45:
            cand.append((c2[j][0] + fx, c2[j][1] + fy, a))
    eyes = None; best = 1e9
    for i in range(len(cand)):
        for j in range(i + 1, len(cand)):
            (x1, y1, a1), (x2, y2, a2) = cand[i], cand[j]
            dx = abs(x2 - x1); dy = abs(y2 - y1)
            if 0.18 * fw < dx < 0.6 * fw and dy < 0.25 * dx:
                sc = abs(a1 - a2) / max(a1, a2) + dy / dx + abs((x1 + x2) / 2 - (fx + fw / 2)) / fw
                if sc < best: best = sc; eyes = sorted([(x1, y1), (x2, y2)])
    return dict(face=[int(fx), int(fy), int(fw), int(fh)], eyes=eyes)
