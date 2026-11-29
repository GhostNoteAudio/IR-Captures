import math, sys
import numpy as np
from tracelib import *
from spk import wp, FS, wrap
from cfg import CFG
RH = dict(v30=441, f25=440, pb=482, silverbird=454, tornado=454, dv77=442, reaper=444, hesu=446, lcfr=451, bluemarvel=447, c1235=448, g12k=442, sheffield=436)
for key in (sys.argv[1:] or list(CFG)):
    c = CFG[key]
    f = load_rgb(wp(key + '_frame.png')).mean(2)
    dog = np.abs(blur(f, 2.2) - blur(f, 7.0))
    nh, a0 = c['holes'], c.get('hole_a0', 0.0)
    res, rad, pts = [], [], []
    w = 15
    yy, xx = np.mgrid[-w:w + 1, -w:w + 1]
    for i in range(nh):
        a = math.radians(a0 + i * 360 / nh)
        px, py = 500 + RH[key] * math.sin(a), 500 - RH[key] * math.cos(a)
        xi, yi = int(round(px)), int(round(py))
        if xi - w < 0 or yi - w < 0 or xi + w >= FS or yi + w >= FS:
            continue
        patch = dog[yi - w:yi + w + 1, xi - w:xi + w + 1].copy()
        patch[np.hypot(xx, yy) > w] = 0
        k = np.unravel_index(np.argmax(patch), patch.shape)
        m = np.where((patch > 0.6 * patch.max()) & (np.hypot(xx - (k[1] - w), yy - (k[0] - w)) < 7), patch, 0)
        x, y = xi + (m * xx).sum() / m.sum(), yi + (m * yy).sum() / m.sum()
        pts.append((x, y))
        res.append(wrap(math.degrees(math.atan2(x - 500, -(y - 500))) - a0 - i * 360 / nh, 360))
        rad.append(math.hypot(x - 500, y - 500))
    pa = np.array(pts)
    cx, cy, r, rms, _ = fit_circle(pa[:, 0], pa[:, 1], k=3.0) if len(pa) >= 4 else (500, 500, 0, 0, 0)
    res2 = [wrap(math.degrees(math.atan2(x - cx, -(y - cy))) - a0 - i * 360 / nh, 360) for i, (x, y) in enumerate(pts)] if len(pts) == nh else res
    print(f'{key:11s} res ' + ' '.join(f'{v:5.1f}' for v in res) + f' | med {np.median(res):5.2f} | hole-circle centre ({cx - 500:5.1f},{cy - 500:5.1f}) r={r:.0f} rms={rms:.1f} | res about it med {np.median(res2):5.2f}')
