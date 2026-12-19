#!/usr/bin/env python3
"""Generates the street scene and the walking minifigure poses (LDraw units, -Y = up).

Outputs:
  out/ulica_scena.ldr      - static street scene + minifigure in the first pose (import into Studio)
  out/klatki/klatka_NNN.ldr - one full scene per animation frame (for Studio stop-motion)
  out/poses.json            - per-frame part matrices + camera, used by the three.js renderer
"""
import json, math, os, sys
import numpy as np

DUR = 10.0          # seconds
FPS = 25            # frames for the rendered video
STUDIO_FPS = int(sys.argv[1]) if len(sys.argv) > 1 else 10   # frames exported for Studio

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
os.makedirs(os.path.join(OUT, 'klatki'), exist_ok=True)

# ---------------------------------------------------------------- helpers
def T(x, y, z):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m

def Rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]])

def Ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]])

def M(vals):
    """LDraw line values x y z a b c d e f g h i -> 4x4"""
    x, y, z, a, b, c, d, e, f, g, h, i = vals
    return np.array([[a, b, c, x], [d, e, f, y], [g, h, i, z], [0, 0, 0, 1]], float)

def line(color, m, part):
    r = m[:3, :3]; t = m[:3, 3]
    nums = [t[0], t[1], t[2], *r[0], *r[1], *r[2]]
    return f"1 {color} " + ' '.join(f"{v:.4f}".rstrip('0').rstrip('.') if abs(v) > 1e-9 else '0' for v in nums) + f" {part}"

# ---------------------------------------------------------------- colours
BLACK, BLUE, GREEN, RED, YELLOW, WHITE = 0, 1, 2, 4, 14, 15
TAN, BROWN, LBG, DBG, DTAN, DRED, MEDBLUE = 19, 70, 71, 72, 28, 320, 73
SAND_BLUE, TRANS_LBLUE, TRANS_YELLOW, ORANGE, DGREEN = 379, 43, 46, 25, 288

# ---------------------------------------------------------------- street
scene = ["0 Ulica - spacer ludzika LEGO", "0 Name: ulica_scena.ldr", "0 Author: generated", ""]

# Road baseplates along X (road runs along X after a 90 deg turn if needed - see ROAD_ROT)
ROAD_ROT = Ry(math.pi / 2)
for bx in (-1280, -640, 0, 640, 1280):
    scene.append(line(LBG, T(bx, 0, 0) @ ROAD_ROT, '44336p01.dat'))
# Plain baseplates behind (building side) and in front
for bx in (-1280, -640, 0, 640, 1280):
    scene.append(line(LBG, T(bx, 0, 640), '3811.dat'))
    scene.append(line(LBG, T(bx, 0, -640), '3811.dat'))

WALK_Z = 225          # sidewalk line the minifig walks on (far side of the road)
FACADE_Z = 410        # building facades


def building(x0, width, courses, wall, trim, door_col=None):
    """Facade 1 stud deep along X starting at x0 (left edge), running bond of 1x2/1x1 bricks."""
    out = []
    floor = 6
    for k in range(courses):
        cells = []
        for s in range(width):
            c = wall
            fk = k % floor
            if k == courses - 1 or (fk == 0 and k > 0):
                c = trim
            if 2 <= fk <= 4 and k >= floor and (s % 4) in (1, 2) and 0 < s < width - 1:
                c = TRANS_LBLUE
            if k < floor and 2 <= fk <= 4 and (s % 6) in (1, 2) and door_col is None:
                c = TRANS_LBLUE
            if door_col is not None and k < floor:
                if door_col <= s < door_col + 2 and k < 4:
                    c = BROWN
                elif (s in (door_col - 4, door_col - 3, door_col + 5, door_col + 6)) and 1 <= k <= 4 \
                        and 0 < s < width - 1:
                    c = TRANS_LBLUE
            cells.append(c)
        y = -24 * (k + 1)
        s = 0
        parity = k % 2
        while s < width:
            if s + 1 < width and cells[s] == cells[s + 1] and (s % 2) == parity:
                out.append(line(cells[s], T(x0 + s * 20 + 20, y, FACADE_Z), '3004.dat'))
                s += 2
            else:
                out.append(line(cells[s], T(x0 + s * 20 + 10, y, FACADE_Z), '3005.dat'))
                s += 1
    return out


blds = [  # width (studs), courses, wall, trim, door column
    (12, 19, RED, WHITE, None), (10, 13, TAN, DTAN, 4), (14, 25, SAND_BLUE, WHITE, None),
    (10, 19, DTAN, BROWN, 4), (12, 13, MEDBLUE, WHITE, 5), (12, 25, DRED, TAN, None),
    (10, 19, YELLOW, WHITE, 4), (14, 13, LBG, DBG, 6), (12, 19, ORANGE, WHITE, None),
]
x = -760
for w, h, wall, trim, door in blds:
    scene += building(x, w, h, wall, trim, door)
    x += w * 20

# Lamp posts and trees on the far sidewalk, between road and buildings
for lx in range(-700, 1300, 240):
    for k in range(7):
        scene.append(line(BLACK, T(lx, -24 * (k + 1), WALK_Z + 75), '3062b.dat'))
    scene.append(line(BLACK, T(lx, -24 * 7 - 8, WALK_Z + 75) @ M([0, 0, 0, 1, 0, 0, 0, -1, 0, 0, 0, -1]), '4740.dat'))
    scene.append(line(TRANS_YELLOW, T(lx, -24 * 7, WALK_Z + 75), '3062b.dat'))
for tx in range(-580, 1300, 240):
    scene.append(line(GREEN, T(tx, -8, WALK_Z + 110), '3471.dat'))

# Trees on the near sidewalk (foreground parallax)
for tx in range(-500, 1300, 360):
    scene.append(line(DGREEN, T(tx, -8, -260), '2435.dat'))

STATIC = [l for l in scene if l != '0']

# ---------------------------------------------------------------- minifigure
TORSO_C, ARM_C, LEG_C, SKIN, HAIR = RED, RED, BLUE, YELLOW, BROWN
FIG = {  # name: (part, colour, base matrix relative to torso origin)
    'hair':  ('3901.dat', HAIR, T(0, -24, 0)),
    'head':  ('3626bp01.dat', SKIN, T(0, -24, 0)),
    'torso': ('973p0l.dat', TORSO_C, T(0, 0, 0)),
    'armR':  ('3818.dat', ARM_C, M([-15.552, 9, 0, 0.985, -0.17, 0, 0.17, 0.985, 0, 0, 0, 1])),
    'armL':  ('3819.dat', ARM_C, M([15.552, 9, 0, 0.985, 0.17, 0, -0.17, 0.985, 0, 0, 0, 1])),
    'handR': ('3820.dat', SKIN, M([-23.69, 26.774, -9.898, 0.985, -0.12, 0.12, 0.17, 0.696, -0.696, 0, 0.707, 0.707])),
    'handL': ('3820.dat', SKIN, M([23.69, 26.774, -9.898, 0.985, 0.12, -0.12, -0.17, 0.696, -0.696, 0, 0.707, 0.707])),
    'hips':  ('3815.dat', LEG_C, T(0, 32, 0)),
    'legR':  ('3816.dat', LEG_C, T(0, 44, 0)),
    'legL':  ('3817.dat', LEG_C, T(0, 44, 0)),
}
SH_R, SH_L, HIP = T(-15.552, 9, 0), T(15.552, 9, 0), T(0, 44, 0)
inv = np.linalg.inv

LEG_A = math.radians(30)
ARM_A = math.radians(32)
STEP_HZ = 1.0       # full gait cycles per second (2 steps)
LEG_LEN = 28.0
SPEED = 4 * LEG_LEN * math.sin(LEG_A) * STEP_HZ   # LDU per second
X_START = -SPEED * DUR / 2


def head_turn(t):
    """Glance towards the camera between 4.5 s and 6.5 s."""
    if 4.5 < t < 6.5:
        u = (t - 4.5) / 2.0
        return math.radians(60) * math.sin(math.pi * u) ** 2
    return 0.0


def pose(t):
    ease = min(1.0, t / 0.5)                   # start gently from standing
    ph = 2 * math.pi * STEP_HZ * t
    a = LEG_A * math.sin(ph) * ease
    arm = ARM_A * math.sin(ph) * ease
    # distance: integral of speed with ease-in
    dist = SPEED * (t - 0.25) if t >= 0.5 else SPEED * t * t
    x = X_START + dist
    y = -(44 + LEG_LEN * math.cos(a))           # stance leg keeps the sole on the ground
    body = T(x, y, WALK_Z) @ Ry(-math.pi / 2)  # face +X
    lean = Rx(math.radians(-2.5) * ease)
    H = Ry(head_turn(t))
    rel = {
        'hair': H @ FIG['hair'][2], 'head': H @ FIG['head'][2],
        'torso': FIG['torso'][2], 'hips': FIG['hips'][2],
        'legR': HIP @ Rx(-a) @ inv(HIP) @ FIG['legR'][2],
        'legL': HIP @ Rx(a) @ inv(HIP) @ FIG['legL'][2],
        'armR': SH_R @ Rx(arm) @ inv(SH_R) @ FIG['armR'][2],
        'handR': SH_R @ Rx(arm) @ inv(SH_R) @ FIG['handR'][2],
        'armL': SH_L @ Rx(-arm) @ inv(SH_L) @ FIG['armL'][2],
        'handL': SH_L @ Rx(-arm) @ inv(SH_L) @ FIG['handL'][2],
    }
    return {k: body @ lean @ v for k, v in rel.items()}, x


def camera(t, fx):
    # tracking shot from the road side, slightly ahead of the figure, eye level ~ 1.5 minifig
    cx = fx + 175 + 25 * math.sin(t * 0.4)
    return {'pos': [cx, -70, WALK_Z - 420], 'target': [fx + 25, -62, WALK_Z]}


def fig_lines(p):
    return [line(FIG[k][1], p[k], FIG[k][0]) for k in FIG]


# ---------------------------------------------------------------- write files
with open(os.path.join(OUT, 'static.ldr'), 'w') as f:
    f.write('\n'.join(STATIC) + '\n')

p0, _ = pose(0)
with open(os.path.join(OUT, 'ulica_scena.ldr'), 'w') as f:
    f.write('\n'.join(STATIC + ['0 // Ludzik', *fig_lines(p0)]) + '\n')

frames = []
for i in range(int(DUR * FPS)):
    t = i / FPS
    p, fx = pose(t)
    frames.append({'t': t, 'parts': {k: (v.T.flatten().tolist()) for k, v in p.items()}, 'cam': camera(t, fx)})
json.dump({'fig': {k: [v[0], v[1]] for k, v in FIG.items()}, 'frames': frames},
          open(os.path.join(OUT, 'poses.json'), 'w'))

n = int(DUR * STUDIO_FPS)
for i in range(n):
    t = i / STUDIO_FPS
    p, _ = pose(t)
    with open(os.path.join(OUT, 'klatki', f'klatka_{i + 1:03d}.ldr'), 'w') as f:
        f.write('\n'.join([f'0 Klatka {i + 1}/{n} (t = {t:.2f} s)', f'0 Name: klatka_{i + 1:03d}.ldr', '']
                          + STATIC + ['0 // Ludzik', *fig_lines(p)]) + '\n')
print('static lines', len(STATIC), 'frames', len(frames), 'studio frames', n, 'walk', round(SPEED * DUR), 'LDU')
