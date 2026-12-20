import json, math, sys, numpy as np, cv2
sys.path.insert(0, '/tmp/claude-0/s/567937301956/scratchpad/render')
from ldlib import *
W, H = 944, 530
meas = json.load(open('shot1_meas.json'))
R='/tmp/claude-0/s/567937301956/scratchpad/ref2/full/r_%04d.png'

# split hands merged with the face (frames where face bbox is too wide)
for m in meas:
    fx, fy, fw, fh = m['face']
    if fw > 300:
        im = cv2.imread(R % (m['n'] + 1)); hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
        h, s, v = [hsv[..., i].astype(int) for i in range(3)]
        skin = ((h >= 14) & (h <= 30) & (s >= 170) & (v >= 110))
        # true face: 235 px wide, placed on the side away from the merged hand (hand is screen-left here)
        face_x0 = fx + fw - 238
        hand = skin.copy(); hand[:, face_x0:] = False; hand[:, :fx] = False
        ys, xs = np.nonzero(hand[fy:fy + fh + 40, :]); ys = ys + fy
        if len(xs) > 500:
            m['hands'].append(dict(c=[float(xs.mean()), float(ys.mean())], area=int(len(xs)), bbox=[]))
        m['face'] = [face_x0, fy, 238, fh if fh < 215 else 210]
        m['eyes'] = None
# interpolate missing eyes from neighbours (relative to face box)
def eyerel(m):
    fx, fy, fw, fh = m['face']; e = m['eyes']
    return [(e[0][0] - fx) / fw, (e[0][1] - fy) / fh, (e[1][0] - fx) / fw, (e[1][1] - fy) / fh]
known = [i for i, m in enumerate(meas) if m['eyes']]
for i, m in enumerate(meas):
    if not m['eyes']:
        a = max(k for k in known if k < i); b = min(k for k in known if k > i)
        ra, rb = np.array(eyerel(meas[a])), np.array(eyerel(meas[b]))
        r = ra + (rb - ra) * (i - a) / (b - a)
        fx, fy, fw, fh = m['face']
        m['eyes'] = [[fx + r[0] * fw, fy + r[1] * fh], [fx + r[2] * fw, fy + r[3] * fh]]

def project(P, cam_pos, f):
    d = P - cam_pos                         # camera looks along +Z, image x = +X, image y = +Y (LDraw y is down)
    return np.array([W / 2 + f * d[0] / d[2], H / 2 + f * d[1] / d[2]])

HEAD_EYES = np.array([0, 10.2, -11.5, 1.0])
HAND_C = np.array([0, -1.5, -7.0, 1.0])
BODY = standing(0, 0, 0, 0)
SIDES = {'R': (SH_R, HAND_R), 'L': (SH_L, HAND_L)}

def head_mat(yaw, roll):
    return BODY @ NECK @ Ry(D(yaw)) @ Rz(D(roll))

def hand_world(side, ang):
    sh, hand = SIDES[side]
    rot = sh @ Rx(-D(ang)) @ inv(sh)
    return (BODY @ rot @ hand @ HAND_C)[:3]

def solve(fov):
    f = (H / 2) / math.tan(math.radians(fov) / 2)
    out = []; err = 0; cnt = 0
    prev = {'R': 10.0, 'L': 10.0}
    for m in meas:
        fx, fy, fw, fh = m['face']
        (x1, y1), (x2, y2) = m['eyes']
        roll = math.degrees(math.atan2(y2 - y1, x2 - x1))
        off = ((x1 + x2) / 2 - (fx + fw / 2)) / (fw / 2)
        yaw = -math.degrees(math.asin(max(-0.6, min(0.6, off))))
        Hm = head_mat(yaw, roll)
        eye_w = (Hm @ HEAD_EYES)[:3]
        axis_w = (Hm @ np.array([0, 10.2, 0, 1.0]))[:3]
        Z = f * 24.0 / fw                     # depth of the head axis
        u, v = (x1 + x2) / 2, (y1 + y2) / 2
        Ze = Z - (axis_w[2] - eye_w[2])
        cam = eye_w - np.array([(u - W / 2) * Ze / f, (v - H / 2) * Ze / f, Ze])
        # arms from hands
        hc = project(axis_w, cam, f)
        arms = {}
        for side in 'RL':
            cands = [h for h in m['hands'] if (h['c'][0] < hc[0]) == (side == 'R')]
            if cands:
                h = max(cands, key=lambda h: h['area'])
                best = None
                for ang in np.arange(-30, 200, 1.0):
                    p = project(hand_world(side, ang), cam, f)
                    e = np.hypot(*(p - np.array(h['c'])))
                    e += 0.15 * abs(ang - prev[side])           # temporal smoothness
                    if best is None or e < best[0]: best = (e, ang)
                arms[side] = float(best[1]); err += best[0]; cnt += 1
            else:
                arms[side] = None
        out.append(dict(n=m['n'], cam=cam.tolist(), yaw=yaw, roll=roll, armR=arms['R'], armL=arms['L']))
        for s_ in 'RL':
            if arms[s_] is not None: prev[s_] = arms[s_]
    return out, err / max(cnt, 1)

if __name__ == "__main__" and len(sys.argv) == 1:
  for fov in (30, 35, 40, 45, 50, 55, 60):
    print('fov', fov, 'mean hand error px %.1f' % solve(fov)[1])

if __name__ == '__main__' and len(sys.argv) > 1:
    fov = float(sys.argv[1]); f = (H / 2) / math.tan(math.radians(fov) / 2)
    out, e = solve(fov)
    for o, m in zip(out, meas):
        cam = np.array(o['cam'])
        s = f"{o['n']:2d} cam {cam.round(1)} yaw {o['yaw']:5.1f} roll {o['roll']:5.1f} |"
        for side in 'RL':
            a = o['arm' + side]
            if a is None: s += f" {side}: -        "; continue
            p = project(hand_world(side, a), cam, f)
            cands = [h for h in m['hands'] if (h['c'][0] < project((head_mat(o['yaw'], o['roll']) @ np.array([0, 10.2, 0, 1.0]))[:3], cam, f)[0]) == (side == 'R')]
            h = max(cands, key=lambda h: h['area'])['c']
            s += f" {side}:{a:6.1f} pred({p[0]:4.0f},{p[1]:4.0f}) meas({h[0]:4.0f},{h[1]:4.0f})"
        print(s)
    # reach: range of hand positions over all angles
    cam = np.array(out[10]['cam'])
    for side in 'RL':
        pts = np.array([project(hand_world(side, a), cam, f) for a in range(-30, 200, 10)])
        print(side, 'reach x', pts[:, 0].min().round(), pts[:, 0].max().round(), 'y', pts[:, 1].min().round(), pts[:, 1].max().round())
