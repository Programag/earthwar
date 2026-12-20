#!/usr/bin/env python3
"""LEGO restaurant scene in four shots (9.7 s), stop-motion at 15 poses/s, output 30 fps.

Writes film/ldr/frame_NNN.ldr (one LDraw model per unique pose), film/job.json for the renderer
and film/timeline.json (which unique frame is shown at each output frame + subtitles).
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ldlib import *

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'film')
os.makedirs(os.path.join(OUT, 'ldr'), exist_ok=True)

FPS_OUT, DUR = 30, 9.667
W, H = int(sys.argv[1]) if len(sys.argv) > 1 else 1440, int(sys.argv[2]) if len(sys.argv) > 2 else 810

BLACK, WHITE, DBG, LBG, SANDG, BLY, RB, DRED, RED, GREEN, PGOLD, DTAN, TAN, DBROWN = \
    0, 15, 72, 71, 378, 226, 70, 320, 4, 2, 297, 28, 19, 308

MAN = dict(hair='25972.dat', hairC=BLACK, head='3626cpx5.dat', torso='973p18.dat', torsoC=BLACK, legC=BLACK)
WOMAN = dict(hair='40251.dat', hairC=BLY, head='3626cp8s.dat', torso='973pbj.dat', torsoC=SANDG, legC=SANDG)
OFFICER = dict(hair='21788.dat', hairC=RB, head='3626bp01.dat', torso='973pu3.dat', torsoC=DBG, legC=DBG)
DINERS = [
    dict(hair='3901.dat', hairC=BLACK, head='3626bp01.dat', torso='973p18.dat', torsoC=BLACK, legC=BLACK),
    dict(hair='21788.dat', hairC=BLACK, head='3626bp01.dat', torso='973pu3.dat', torsoC=DBG, legC=DBG),
    dict(hair='2632.dat', hairC=RB, head='3626cp8s.dat', torso='973pbj.dat', torsoC=DRED, legC=DRED),
    dict(hair='3901.dat', hairC=DBROWN, head='3626bp01.dat', torso='973p18.dat', torsoC=BLACK, legC=BLACK),
    dict(hair='40251.dat', hairC=BLACK, head='3626cp8s.dat', torso='973pbj.dat', torsoC=BLACK, legC=BLACK),
]


def col_stack(x, z, y0, n, color, part='3062b.dat'):
    return [line(color, T(x, y0 - 24 * (k + 1), z), part) for k in range(n)]


# ------------------------------------------------------------------ sets
def set_greeting():
    """Shot 1 backdrop around x = -600: flowers in a gold vase, bright window, dark red curtain."""
    X = -600
    L = []
    # table with vase (left, behind)
    for k in range(2):
        L.append(line(DBROWN, T(X - 75, -24 * (k + 1), 110), '3001.dat'))
    L += [line(PGOLD, T(X - 75, -48 - 24 * (k + 1), 110), '3941.dat') for k in range(2)]
    L.append(line(PGOLD, T(X - 75, -96 - 8, 110), '4740.dat'))
    for i, (dx, dz, h) in enumerate([(-12, 0, 2), (10, -6, 3), (0, 8, 4), (-20, -10, 1), (18, 6, 2), (-4, -14, 3)]):
        for k in range(h):
            L.append(line(GREEN, T(X - 75 + dx * (1 + 0.3 * k), -104 - 24 * (k + 1), 110 + dz), '3062b.dat' if k == 0 else '3741.dat'))
        y = -104 - 24 * (h + 1)
        for j, (ex, ez) in enumerate([(0, 0), (10, -4), (-8, 6)]):
            L.append(line(RED, T(X - 75 + dx * (1 + 0.3 * h) + ex, y + 6 * j, 110 + dz + ez) @ Ry(D(40 * i + 50 * j)) @ Rx(D(20 * (j - 1))), '4728.dat'))
    # curtain folds on the right
    for i in range(7):
        L += col_stack(X + 70 + i * 17, 130 + (i % 2) * 10, 0, 14, DRED)
    return L


def set_lobby():
    """Shots 2-4: warm cinema lobby. Wood pillar, curtains, background guests."""
    L = []
    L += col_stack(-75, -70, 0, 12, DBROWN)          # pillar, foreground left
    L += col_stack(-75, -50, 0, 12, DBROWN)
    for i in range(5):                               # curtain behind, right
        L += col_stack(70 + i * 17, 150 + (i % 2) * 10, 0, 14, DRED)
    for i in range(3):                               # second curtain, left
        L += col_stack(-170 + i * 17, 170 + (i % 2) * 10, 0, 14, DRED)
    spots = [(-40, 260, 20), (40, 300, -30), (130, 280, 200), (-120, 330, 160), (200, 340, -10)]
    for (x, z, yaw), fig in zip(spots, DINERS):
        L += minifig(standing(x, -10, z, yaw), fig, {'armR': 15, 'armL': 30})
    return L


# ------------------------------------------------------------------ animation helpers
def curve(t, keys):
    """Smooth (cubic Hermite / Catmull-Rom) curve through (time, value) keys; flat at the ends."""
    if t <= keys[0][0]: return keys[0][1]
    if t >= keys[-1][0]: return keys[-1][1]
    for i in range(len(keys) - 1):
        t0, v0 = keys[i]; t1, v1 = keys[i + 1]
        if t0 <= t <= t1:
            break
    def slope(j):
        if j == 0 or j == len(keys) - 1: return 0.0
        return (keys[j + 1][1] - keys[j - 1][1]) / (keys[j + 1][0] - keys[j - 1][0])
    h = t1 - t0; u = (t - t0) / h
    m0, m1 = slope(i) * h, slope(i + 1) * h
    u2, u3 = u * u, u * u * u
    return (2 * u3 - 3 * u2 + 1) * v0 + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * v1 + (u3 - u2) * m1


def smoother(u):
    u = min(1.0, max(0.0, u)); return u * u * u * (u * (u * 6 - 15) + 10)


def shake(t, amp, seed=0.0):
    """Gentle hand-held camera drift."""
    return amp * (0.6 * math.sin(1.7 * t + seed) + 0.3 * math.sin(3.1 * t + 2 * seed + 1) + 0.1 * math.sin(7.3 * t + seed))


def cam_with_shake(c, t, amp=0.7):
    p = list(c['pos']); g = list(c['target'])
    p[0] += shake(t, amp, 0.3); p[1] += shake(t, amp * 0.7, 1.9)
    g[0] += shake(t, amp * 0.8, 2.6); g[1] += shake(t, amp * 0.6, 4.1)
    return dict(c, pos=p, target=g)


# ------------------------------------------------------------------ shots
S1, S2, S3, S4, FADE0, FADE1 = 0.0, 1.633, 3.9, 5.35, 8.133, 8.5

ARM_R = [(0, 25), (0.17, 115), (0.33, 100), (0.5, 95), (0.67, 150), (0.86, 22), (1.0, 32), (1.17, 158),
         (1.33, 170), (1.633, 166)]
ARM_L = [(0, 25), (0.17, 115), (0.33, 135), (0.5, 122), (0.67, 150), (0.86, 40), (1.0, 72), (1.17, 36),
         (1.33, 26), (1.633, 26)]
HAND_R = [(0, 0), (0.33, 30), (0.67, 40), (1.0, 0), (1.25, -50), (1.4, -15), (1.52, -50), (1.633, -25)]
HAND_L = [(0, 0), (0.33, -40), (0.67, -40), (1.0, -60), (1.633, 0)]
HEAD_ROLL = [(0, 0), (0.33, 3), (0.67, 0), (1.17, -4), (1.633, -5)]


def shot_greeting(t):
    L = set_greeting()
    pose = dict(armR=curve(t, ARM_R), armL=curve(t, ARM_L), handR=curve(t, HAND_R), handL=curve(t, HAND_L),
                headTilt=-2.5 * math.sin(t * 11) - 1, headRoll=curve(t, HEAD_ROLL), headYaw=5 * math.sin(t * 5.5))
    body = standing(-600, 0, 0, 2.5 * math.sin(t * 4))
    L += minifig(body, MAN, pose)
    cam = cam_with_shake(dict(pos=[-598, -84, -128 + 6 * t], target=[-600, -80, 0], fov=32), t, 0.8)
    return L, cam, dict(focus=128 - 6 * t, aperture=0.0004, maxblur=0.032)


W_POS = (48, 0, 0)
O_POS = (0, -24, 25)


def group(t, woman_face, woman_pose, officer_pose, man_x, man_pose, man_yaw=75):
    L = set_lobby()
    L += minifig(standing(*O_POS, -8), OFFICER, officer_pose)
    L += minifig(standing(*W_POS, -12), WOMAN, dict(woman_pose, face=woman_face))
    if man_x is not None:
        L += minifig(standing(man_x, 0, -45, man_yaw), MAN, man_pose)
    return L


CAM_W = dict(pos=[52, -84, -110], target=[57, -80, 0], fov=30)
CAM_O = dict(pos=[20, -104, -85], target=[25, -96, 25], fov=30)
SWAP = 2.167      # the frame where the smile is replaced by the worried face


def woman_pose(t):
    if t < SWAP:
        return 0, dict(headYaw=curve(t, [(S2, 3), (SWAP, 10)]), headTilt=0)
    return 180, dict(headYaw=curve(t, [(SWAP, -3), (3.0, -6), (S4, -9), (8.5, 12)]),
                     headTilt=curve(t, [(SWAP, 2), (3.2, 5), (S4, 8), (6.5, 4), (8.5, 4)]),
                     headRoll=0.8 * math.sin(t * 3))


def man_state(t):
    k = smoother((t - 1.75) / 0.5)
    x = 172 - 74 * k
    walking = 1 - smoother((t - 2.15) / 0.2)
    sw = 32 * math.sin((t - 1.75) * 13) * walking
    return x, dict(armL=20 + sw, armR=12 - sw * 0.6, legL=-sw * 0.8, legR=sw * 0.8, handL=-20,
                   headYaw=curve(t, [(2.2, 0), (3.0, 12)]))


def officer_pose(t):
    return dict(headYaw=curve(t, [(S2, 8), (S4, 5), (6.2, 0), (7.0, -3), (7.8, 2), (8.5, 3)]),
                headTilt=curve(t, [(S4, 0), (5.9, -2), (6.8, 1), (7.6, -1), (8.5, 0)]) + 1.2 * math.sin(t * 9.5),
                headRoll=curve(t, [(S4, 0), (6.4, 1.5), (7.4, -1), (8.5, 0)]))


def lobby(t, cam, focus):
    face, wp = woman_pose(t)
    mx, mp = man_state(t)
    L = group(t, face, wp, officer_pose(t), mx, mp)
    return L, cam_with_shake(cam, t), dict(focus=focus, aperture=0.0005, maxblur=0.032)


def mix(a, b, k):
    return [x + (y - x) * k for x, y in zip(a, b)]


def at(t):
    if t < S2:
        return shot_greeting(t)
    if t < S3:   # close-up of the woman with a slow push-in
        k = (t - S2) / (S3 - S2)
        return lobby(t, dict(CAM_W, pos=[CAM_W['pos'][0], CAM_W['pos'][1], CAM_W['pos'][2] + 8 * k]), 110 - 8 * k)
    if t < S4:   # pan to the officer
        k = smoother((t - S3) / (S4 - S3))
        w = dict(CAM_W, pos=[CAM_W['pos'][0], CAM_W['pos'][1], CAM_W['pos'][2] + 8])
        return lobby(t, dict(pos=mix(w['pos'], CAM_O['pos'], k), target=mix(w['target'], CAM_O['target'], k),
                             fov=30), 102 + 8 * k)
    u = t - S4
    return lobby(t, dict(CAM_O, pos=[CAM_O['pos'][0] - 1.2 * u, CAM_O['pos'][1], CAM_O['pos'][2] + 1.5 * u]),
                 110 - 1.5 * u)


SUBS = [(0.067, 1.633, "Ah, Landa, you are here."),
        (3.167, 5.333, "Emmanuelle, this is Colonel Hans Landa\nof the SS"),
        (5.333, 8.233, "He\u2019ll be running the security for the premiere.")]

LIGHTS = [
    dict(type='hemi', sky='#ffe2bd', ground='#4a2a18', intensity=1.1),
    dict(type='spot', color='#ffe9d2', intensity=5.5, pos=[-260, -330, -420], target=[20, -70, 0],
         angle=0.5, penumbra=0.9, shadow=True),
    dict(type='spot', color='#ffd8a8', intensity=5.5, pos=[-860, -330, -420], target=[-600, -70, 0],
         angle=0.4, penumbra=0.9, shadow=True),
    dict(type='point', color='#ffb870', intensity=60000, pos=[60, -200, 260], decay=2),
    dict(type='point', color='#ffe6c8', intensity=90000, pos=[-600, -150, 220], decay=2),
]
EMISSIVE = [
    # shot 1: bright window behind the man
    dict(pos=[-590, -150, 300], size=[260, 320, 4], color='#fff1dc', intensity=2.2),
    dict(pos=[-590, -150, 296], size=[10, 320, 4], color='#3a2418', intensity=1),
    # lobby: warm wall + lamps (they turn into bokeh)
    dict(pos=[0, -150, 520], size=[1100, 500, 4], color='#9a5f22', intensity=0.75),
    dict(pos=[-20, -150, 505], size=[30, 500, 4], color='#3b200e', intensity=1),
    dict(pos=[210, -150, 505], size=[24, 500, 4], color='#3b200e', intensity=1),
    dict(pos=[60, -200, 480], size=[10], shape='sphere', color='#fff3dd', intensity=3.0),
    dict(pos=[200, -90, 460], size=[9], shape='sphere', color='#ffe7c2', intensity=3.0),
    dict(pos=[-110, -90, 460], size=[9], shape='sphere', color='#ffe7c2', intensity=2.5),
    dict(pos=[160, -140, 500], size=[50, 160, 4], color='#ffe9c6', intensity=2.5),
    dict(pos=[260, -150, 500], size=[40, 120, 4], color='#ffdcae', intensity=2.0),
    dict(pos=[-150, -130, 500], size=[40, 130, 4], color='#ffd9a0', intensity=1.6),
    dict(pos=[105, -110, 470], size=[14], shape='sphere', color='#fff0d8', intensity=3.0),
    dict(pos=[-60, -170, 470], size=[12], shape='sphere', color='#ffe0b0', intensity=2.5),
    dict(pos=[0, 10, 0], size=[1600, 4, 1200], color='#2a160c', intensity=1),
]

# Stop-motion timing as in the reference: shot 1 animated on ones (30 poses/s), the rest on twos (15/s),
# black after the fade.
n_out = int(round(DUR * FPS_OUT))
pose_times, timeline = [], []
for i in range(n_out):
    t = i / FPS_OUT
    if t >= FADE1:
        timeline.append(-1); continue
    if t < S2:
        pt = round(t, 4)
    else:
        start = max(s for s in (S2, S3, S4) if s <= t)
        pt = round(max(start, math.floor(t * 15 + 1e-6) / 15), 4)
    if not pose_times or pose_times[-1] != pt:
        pose_times.append(pt)
    timeline.append(len(pose_times) - 1)

frames = []
for i, t in enumerate(pose_times):
    L, cam, dof = at(t)
    name = f'frame_{i + 1:03d}.ldr'
    with open(os.path.join(OUT, 'ldr', name), 'w') as f:
        f.write('\n'.join([f'0 Klatka {i + 1}/{len(pose_times)} (t = {t:.3f} s)', f'0 Name: {name}', ''] + L) + '\n')
    frames.append(dict(ldr=f'film/ldr/{name}', cam=cam, dof=dof, t=t))

job = dict(w=W, h=H, exposure=1.0, background='#1b0e07', edges=False, lights=LIGHTS, emissive=EMISSIVE,
           frames=frames)
json.dump(job, open(os.path.join(OUT, 'job.json'), 'w'))
json.dump(dict(fps=FPS_OUT, frames=timeline, subs=SUBS, dur=DUR, fade=[FADE0, FADE1]),
          open(os.path.join(OUT, 'timeline.json'), 'w'))
print('unique poses', len(pose_times), 'output frames', n_out)
