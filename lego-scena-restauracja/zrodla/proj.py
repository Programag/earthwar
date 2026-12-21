import json, math, numpy as np
def project(points, cam, W=944, H=530):
    """LDraw-world points -> pixel coords of a W x H frame, same camera model as the renderers"""
    pos = np.array(cam['pos'], float); tgt = np.array(cam['target'], float)
    f = tgt - pos; f /= np.linalg.norm(f)
    up = np.array([0, -1.0, 0])                       # LDraw: -Y is up
    r = np.cross(f, up); r /= np.linalg.norm(r)       # image right
    u = np.cross(r, f)                                # image up
    fy = (H / 2) / math.tan(math.radians(cam.get('fov', 40)) / 2)
    out = []
    for p in np.atleast_2d(points):
        d = p - pos; z = d @ f
        out.append((W / 2 + fy * (d @ r) / z, H / 2 - fy * (d @ u) / z))
    return np.array(out)
