"""Small helpers for writing LDraw scenes with posable minifigures (LDraw units, -Y = up)."""
import math
import numpy as np

inv = np.linalg.inv


def T(x, y, z):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


def Rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]])


def Ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]])


def Rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])


def M(vals):
    x, y, z, a, b, c, d, e, f, g, h, i = vals
    return np.array([[a, b, c, x], [d, e, f, y], [g, h, i, z], [0, 0, 0, 1]], float)


def fmt(v):
    if abs(v) < 1e-9:
        return '0'
    return f"{v:.4f}".rstrip('0').rstrip('.')


def line(color, m, part):
    r = m[:3, :3]; t = m[:3, 3]
    nums = [t[0], t[1], t[2], *r[0], *r[1], *r[2]]
    return f"1 {color} " + ' '.join(fmt(v) for v in nums) + f" {part}"


D = math.radians

# base placement of minifig parts relative to the torso origin (from LDraw 76382 / 3815c01)
SH_R, SH_L, HIP, NECK = T(-15.552, 9, 0), T(15.552, 9, 0), T(0, 44, 0), T(0, -24, 0)
ARM_R = M([-15.552, 9, 0, 0.985, -0.17, 0, 0.17, 0.985, 0, 0, 0, 1])
ARM_L = M([15.552, 9, 0, 0.985, 0.17, 0, -0.17, 0.985, 0, 0, 0, 1])
HAND_R = M([-23.69, 26.774, -9.898, 0.985, -0.12, 0.12, 0.17, 0.696, -0.696, 0, 0.707, 0.707])
HAND_L = M([23.69, 26.774, -9.898, 0.985, 0.12, -0.12, -0.17, 0.696, -0.696, 0, 0.707, 0.707])
# wrist axis: the hand pin runs along the hand's local Z axis
YELLOW = 14


def minifig(place, fig, pose=None):
    """place: 4x4 matrix of the torso origin. fig: dict of parts/colours. pose: dict of angles (deg).

    pose keys: armR, armL (shoulder, + = forward/up), handR, handL (wrist), legR, legL (+ = forward),
               headYaw (+ = turn to figure's left), headTilt, headRoll, face (0 or 180: 2-sided heads)
    """
    p = dict(armR=0, armL=0, handR=0, handL=0, legR=0, legL=0, headYaw=0, headTilt=0, headRoll=0, face=0,
             splayR=0, splayL=0, faceYaw=0)
    p.update(pose or {})
    sk = fig.get('skin', YELLOW)
    out = []
    head = NECK @ Ry(D(p['headYaw'])) @ Rx(D(p['headTilt'])) @ Rz(D(p['headRoll']))
    if fig.get('hair'):
        out.append(line(fig['hairC'], place @ head, fig['hair']))
    # faceYaw turns only the head piece inside the hair (as on a real minifig: the hair stays put)
    out.append(line(sk, place @ head @ Ry(D(p['faceYaw'])) @ Ry(D(p['face'])), fig['head']))
    out.append(line(fig['torsoC'], place, fig['torso']))
    armC = fig.get('armC', fig['torsoC'])
    for side, sh, arm, hand, part in (('R', SH_R, ARM_R, HAND_R, '3818.dat'), ('L', SH_L, ARM_L, HAND_L, '3819.dat')):
        a = -D(p['arm' + side])          # rotation about X: negative swings the arm forward (-Z is front)
        sgn = 1 if side == 'L' else -1   # splay: small sideways tilt at the shoulder (outwards +)
        rot = sh @ Rz(D(sgn * p['splay' + side])) @ Rx(a) @ inv(sh)
        out.append(line(armC, place @ rot @ arm, part))
        out.append(line(fig.get('handC', sk), place @ rot @ hand @ Rz(D(p['hand' + side])), '3820.dat'))
    legC = fig.get('legC', 0)
    out.append(line(fig.get('hipC', legC), place @ T(0, 32, 0), '3815.dat'))
    out.append(line(legC, place @ HIP @ Rx(-D(p['legR'])) @ inv(HIP) @ HIP, '3816.dat'))
    out.append(line(legC, place @ HIP @ Rx(-D(p['legL'])) @ inv(HIP) @ HIP, '3817.dat'))
    return out


def standing(x, y_ground, z, yaw_deg):
    """Torso origin for a minifig whose feet stand at y_ground; yaw 0 = facing -Z."""
    return T(x, y_ground - 72, z) @ Ry(D(yaw_deg))
