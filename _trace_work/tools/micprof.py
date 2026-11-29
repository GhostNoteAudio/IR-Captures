"""Silhouette profile of each upright mic reference: per row the left/right edge. Writes mic/<key>_prof.json and prints a summary."""
import json, os, sys
import numpy as np
from tracelib import load_rgb, blur

HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.join(HERE, 'mic')
KEYS = ['sm57', 'sm58', 'at2020', 'e609', 'lct440', 'szr2', 'szr1']


def profile(key, thr=70.0):
    rgb = load_rgb(os.path.join(M, key + '_up.png'))
    bg = np.median(rgb[:6, :6].reshape(-1, 3), 0)
    d = np.abs(rgb - bg).sum(2)
    d = blur(d, 0.7)
    mask = d > thr
    # keep rows where the object is at least 6 px wide
    ys = np.nonzero(mask.sum(1) >= 6)[0]
    y0, y1 = int(ys.min()), int(ys.max())
    xl, xr = [], []
    for y in range(y0, y1 + 1):
        xs = np.nonzero(mask[y])[0]
        # sub-pixel edge by linear interpolation of the distance field
        def edge(i, step):
            a, b = d[y, i - step], d[y, i]
            return i - step * (b - thr) / max(b - a, 1e-6)
        xl.append(float(edge(xs[0], 1)) if xs[0] > 0 else float(xs[0]))
        xr.append(float(edge(xs[-1], -1)) if xs[-1] < mask.shape[1] - 1 else float(xs[-1]))
    xl, xr = np.array(xl), np.array(xr)
    cx = float(np.median((xl + xr) / 2))
    hw = (xr - xl) / 2
    json.dump(dict(y0=y0, y1=y1, cx=cx, hw=hw.tolist(), bg=bg.tolist()), open(os.path.join(M, key + '_prof.json'), 'w'))
    return y0, y1, cx, hw, (xl + xr) / 2


if __name__ == '__main__':
    for key in sys.argv[1:] or KEYS:
        y0, y1, cx, hw, mid = profile(key)
        print(f'{key}: y {y0}..{y1} (len {y1 - y0 + 1})  axis x={cx:.1f}  axis wander {np.percentile(mid, 5) - cx:+.1f}..{np.percentile(mid, 95) - cx:+.1f}  max half-width {hw.max():.1f}')
        print('   hw every 20px: ' + ' '.join(f'{y0 + i}:{hw[i]:.0f}' for i in range(0, len(hw), 20)))
        dj = np.abs(np.diff(blur(hw[None, :].repeat(3, 0), 0.01)[1]))
        steps = [y0 + i for i in range(1, len(dj) - 1) if dj[i] > 2.2 and dj[i] >= dj[i - 1] and dj[i] >= dj[i + 1]]
        print('   steps at y: ' + ' '.join(str(s) for s in steps))
