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

FPS_OUT, FPS_POSE, DUR = 30, 15, 9.7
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


# ------------------------------------------------------------------ shots
ARM_POSES = [  # (armR, armL, handR, handL, headTilt, headRoll)
    (25, 25, 0, 0, 0, 0), (120, 115, 20, -20, -4, 0), (95, 140, 30, -40, -3, 3), (100, 35, 0, 0, 2, -3),
    (150, 150, 40, -40, -6, 0), (15, 40, 0, 0, 3, 2), (20, 85, 0, -60, 0, 4), (160, 30, -30, 0, -4, -4),
    (170, 25, -50, 0, -5, -5), (165, 25, -40, 0, -5, -4),
]


def shot_greeting(t):
    i = min(int(t / (1.633 / len(ARM_POSES))), len(ARM_POSES) - 1)
    aR, aL, hR, hL, tilt, roll = ARM_POSES[i]
    L = set_greeting()
    L += minifig(standing(-600, 0, 0, 0), MAN, dict(armR=aR, armL=aL, handR=hR, handL=hL, headTilt=tilt,
                                                     headRoll=roll, headYaw=6 * math.sin(t * 9)))
    cam = dict(pos=[-598 + 2 * math.sin(t * 2), -84, -128], target=[-600, -80, 0], fov=32)
    dof = dict(focus=128, aperture=0.0004, maxblur=0.032)
    return L, cam, dof


W_POS = (48, 0, 0)
O_POS = (0, -24, 25)


def group(t, woman_face, woman_pose, officer_pose, man_x, man_pose):
    L = set_lobby()
    L += minifig(standing(*O_POS, -8), OFFICER, officer_pose)
    L += minifig(standing(*W_POS, -12), WOMAN, dict(woman_pose, face=woman_face))
    if man_x is not None:
        L += minifig(standing(man_x, 0, -45, 75), MAN, man_pose)
    return L


def shot_woman(t):
    """1.633 - 4.2 s: close-up of the woman; the man steps in on the right; her smile drops."""
    u = t - 1.633
    worried = u > 0.5
    enter = min(1.0, u / 0.55)
    man_x = 170 - 72 * enter
    swing = 35 * math.sin(u * 14) * (1 - enter) + 20
    L = group(t, 180 if worried else 0,
              dict(headYaw=-6 if worried else 4, headTilt=(4 if worried else 0) + (2 if u > 1.6 else 0)),
              dict(headYaw=8), man_x, dict(armL=swing, armR=-swing / 2 + 10, legL=0, legR=0, handL=-20))
    return L, CAM_W, dict(focus=110, aperture=0.0005, maxblur=0.032)


CAM_W = dict(pos=[52, -84, -110], target=[57, -80, 0], fov=30)
CAM_O = dict(pos=[20, -104, -85], target=[25, -96, 25], fov=30)


def mix(a, b, k):
    return [x + (y - x) * k for x, y in zip(a, b)]


def shot_pan(t):
    """4.2 - 5.333 s: camera pans left and up to the officer."""
    u = (t - 4.2) / (5.333 - 4.2)
    k = u * u * (3 - 2 * u)
    L = group(t, 180, dict(headYaw=-6 - 10 * k, headTilt=6 + 4 * k), dict(headYaw=8 - 4 * k), 98,
              dict(armL=20, armR=10, handL=-20))
    cam = dict(pos=mix(CAM_W['pos'], CAM_O['pos'], k), target=mix(CAM_W['target'], CAM_O['target'], k), fov=30)
    return L, cam, dict(focus=110, aperture=0.0005, maxblur=0.032)


OFF_POSES = [(4, 0, 0), (4, -2, 0), (-2, -3, 2), (-2, -3, 2), (2, 0, 1), (6, 2, 0), (6, 2, -1), (3, 0, 0)]


def shot_officer(t):
    """5.333 - 9.7 s: close-up of the smiling officer, the worried woman lower right."""
    u = t - 5.333
    yaw, tilt, roll = OFF_POSES[min(int(u / 0.55), len(OFF_POSES) - 1)]
    L = group(t, 180, dict(headYaw=14, headTilt=3), dict(headYaw=yaw, headTilt=tilt, headRoll=roll), 98,
              dict(armL=20, armR=10, handL=-20))
    return L, dict(CAM_O, pos=[CAM_O['pos'][0] - 1.5 * u, CAM_O['pos'][1], CAM_O['pos'][2]]), \
        dict(focus=110, aperture=0.0005, maxblur=0.032)


def at(t):
    if t < 1.633: return shot_greeting(t)
    if t < 4.2: return shot_woman(t)
    if t < 5.333: return shot_pan(t)
    return shot_officer(t)


SUBS = [(0.0, 1.633, "Ah, Landa, you are here."),
        (3.5, 5.333, "Emmanuelle, this is Colonel Hans Landa\nof the SS"),
        (5.333, 9.45, "He\u2019ll be running the security for the premiere.")]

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

n_pose = int(round(DUR * FPS_POSE))
frames, files = [], []
for i in range(n_pose):
    t = i / FPS_POSE
    L, cam, dof = at(t)
    name = f'frame_{i + 1:03d}.ldr'
    with open(os.path.join(OUT, 'ldr', name), 'w') as f:
        f.write('\n'.join([f'0 Klatka {i + 1}/{n_pose} (t = {t:.3f} s)', f'0 Name: {name}', ''] + L) + '\n')
    frames.append(dict(ldr=f'film/ldr/{name}', cam=cam, dof=dof, t=t))

job = dict(w=W, h=H, exposure=1.0, background='#1b0e07', edges=False, lights=LIGHTS, emissive=EMISSIVE,
           frames=frames)
json.dump(job, open(os.path.join(OUT, 'job.json'), 'w'))
n_out = int(round(DUR * FPS_OUT))
json.dump(dict(fps=FPS_OUT, pose_fps=FPS_POSE, frames=[min(int(i / FPS_OUT * FPS_POSE + 1e-6), n_pose - 1)
                                                       for i in range(n_out)], subs=SUBS, dur=DUR),
          open(os.path.join(OUT, 'timeline.json'), 'w'))
print('unique poses', n_pose, 'output frames', n_out)
