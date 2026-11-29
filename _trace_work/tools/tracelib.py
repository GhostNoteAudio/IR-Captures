"""Small raster-to-vector helpers: numpy only, ImageMagick for decoding."""
import math
import subprocess
import numpy as np


def load_rgb(path, resize=None):
    cmd = ['magick', path]
    if resize:
        cmd += ['-resize', resize]
    cmd += ['-depth', '8', 'ppm:-']
    data = subprocess.run(cmd, capture_output=True, check=True).stdout
    parts, idx = [], 0
    while len(parts) < 4:
        while data[idx:idx + 1].isspace():
            idx += 1
        if data[idx:idx + 1] == b'#':
            while data[idx:idx + 1] != b'\n':
                idx += 1
            continue
        j = idx
        while not data[j:j + 1].isspace():
            j += 1
        parts.append(data[idx:j])
        idx = j
    idx += 1
    w, h = int(parts[1]), int(parts[2])
    return np.frombuffer(data, np.uint8, offset=idx).reshape(h, w, 3).astype(np.float32)


def blur(a, sigma):
    r = max(1, int(3 * sigma + 0.5))
    x = np.arange(-r, r + 1)
    k = np.exp(-x * x / (2 * sigma * sigma))
    k /= k.sum()
    p = np.pad(a, ((r, r), (0, 0)), mode='edge')
    out = sum(k[i] * p[i:i + a.shape[0]] for i in range(2 * r + 1))
    p = np.pad(out, ((0, 0), (r, r)), mode='edge')
    return sum(k[i] * p[:, i:i + a.shape[1]] for i in range(2 * r + 1))


def radial(shape, cx, cy):
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    return np.hypot(xx - cx, yy - cy)


_TABLE = {1: ['LB'], 2: ['BR'], 4: ['RT'], 8: ['TL'], 3: ['LR'], 6: ['BT'], 12: ['RL'], 9: ['TB'],
          7: ['LT'], 11: ['TR'], 13: ['RB'], 14: ['BL'], 5: ['LB', 'RT'], 10: ['TL', 'BR']}


def contours(v, t):
    """Marching squares with linear interpolation. Returns list of closed loops (N x 2 arrays, x/y)."""
    v = np.pad(v.astype(np.float32), 1, constant_values=float(min(v.min(), t) - 1))
    H, W = v.shape
    b = v > t
    case = (b[:-1, :-1] * 8 + b[:-1, 1:] * 4 + b[1:, 1:] * 2 + b[1:, :-1] * 1)
    ys, xs = np.nonzero((case > 0) & (case < 15))
    c = case[ys, xs]
    base = ys * W + xs
    E = {'T': 2 * base, 'L': 2 * base + 1, 'B': 2 * (base + W), 'R': 2 * (base + 1) + 1}
    nxt = np.full(2 * H * W, -1, np.int64)
    for cs, segs in _TABLE.items():
        m = c == cs
        for s in segs:
            nxt[E[s[0]][m]] = E[s[1]][m]
    ids = np.nonzero(nxt >= 0)[0]
    bs = ids // 2
    y0, x0 = bs // W, bs % W
    horiz = (ids % 2) == 0
    y1 = np.where(horiz, y0, y0 + 1)
    x1 = np.where(horiz, x0 + 1, x0)
    a, bb = v[y0, x0], v[y1, x1]
    f = (t - a) / (bb - a)
    px = np.zeros(2 * H * W, np.float32)
    py = np.zeros(2 * H * W, np.float32)
    px[ids] = x0 + np.where(horiz, f, 0) - 1
    py[ids] = y0 + np.where(horiz, 0, f) - 1
    seen = np.zeros(2 * H * W, bool)
    loops = []
    nx = nxt.tolist()
    for s in ids.tolist():
        if seen[s]:
            continue
        chain, e = [], s
        while e >= 0 and not seen[e]:
            seen[e] = True
            chain.append(e)
            e = nx[e]
        if len(chain) >= 4:
            ch = np.array(chain)
            loops.append(np.stack([px[ch], py[ch]], 1).astype(np.float64))
    return loops


def area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def _rdp_open(p, eps):
    keep = np.zeros(len(p), bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(p) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        a, b = p[i], p[j]
        d = b - a
        n = math.hypot(d[0], d[1])
        seg = p[i + 1:j]
        if n < 1e-9:
            dist = np.hypot(seg[:, 0] - a[0], seg[:, 1] - a[1])
        else:
            dist = np.abs(d[0] * (seg[:, 1] - a[1]) - d[1] * (seg[:, 0] - a[0])) / n
        k = int(np.argmax(dist))
        if dist[k] > eps:
            k += i + 1
            keep[k] = True
            stack.append((i, k))
            stack.append((k, j))
    return p[keep]


def simplify(p, eps):
    """RDP for a closed loop."""
    far = int(np.argmax(np.hypot(p[:, 0] - p[0, 0], p[:, 1] - p[0, 1])))
    a = _rdp_open(p[:far + 1], eps)
    b = _rdp_open(np.vstack([p[far:], p[:1]]), eps)
    return np.vstack([a[:-1], b[:-1]])


def smooth_path(p, corner_deg=55.0, dmax=4.0, nd=1):
    """Closed polygon -> SVG path data; gentle vertices become short quadratic blends."""
    n = len(p)
    if n < 3:
        return ''
    prev = np.roll(p, 1, 0)
    nxt = np.roll(p, -1, 0)
    e1, e2 = p - prev, nxt - p
    l1 = np.hypot(e1[:, 0], e1[:, 1]) + 1e-12
    l2 = np.hypot(e2[:, 0], e2[:, 1]) + 1e-12
    cosang = np.clip((e1 * e2).sum(1) / (l1 * l2), -1, 1)
    ang = np.degrees(np.arccos(cosang))
    d = np.minimum(np.minimum(l1, l2) * 0.5, dmax)
    f = lambda x: f'{x:.{nd}f}'.rstrip('0').rstrip('.') if nd else f'{x:.0f}'
    out = []
    for i in range(n):
        if ang[i] > corner_deg or d[i] < 0.3:
            pts = [('L', p[i])]
        else:
            a = p[i] - e1[i] / l1[i] * d[i]
            b = p[i] + e2[i] / l2[i] * d[i]
            pts = [('L', a), ('Q', p[i], b)]
        for seg in pts:
            cmd = seg[0] if out else 'M'
            if seg[0] == 'Q' and not out:
                out.append(f'M{f(seg[1][0])} {f(seg[1][1])}')
                cmd = 'Q'
            out.append(cmd + ' '.join(f'{f(q[0])} {f(q[1])}' for q in seg[1:]))
    return ''.join(out) + 'Z'


def trace(field, t, eps=0.35, min_area=10.0, offset=(0.0, 0.0), scale=1.0, nd=1, corner_deg=55.0, dmax=4.0):
    """Trace field > t. Returns (path_d, n_points, loops_kept)."""
    ds, npts, kept = [], 0, []
    for lp in contours(field, t):
        if abs(area(lp)) < min_area:
            continue
        s = simplify(lp, eps)
        if len(s) < 3:
            continue
        q = (s - np.array(offset)) * scale
        kept.append(q)
        npts += len(q)
        ds.append(smooth_path(q, corner_deg, dmax * scale, nd))
    return ''.join(ds), npts, kept


def fit_circle(x, y, iters=6, k=2.5):
    """Least-squares circle with outlier rejection. Returns cx, cy, r, rms."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    m = np.ones(len(x), bool)
    for _ in range(iters):
        A = np.stack([2 * x[m], 2 * y[m], np.ones(m.sum())], 1)
        sol, *_ = np.linalg.lstsq(A, x[m] ** 2 + y[m] ** 2, rcond=None)
        cx, cy = sol[0], sol[1]
        r = math.sqrt(sol[2] + cx * cx + cy * cy)
        res = np.hypot(x - cx, y - cy) - r
        s = np.std(res[m]) + 1e-9
        m = np.abs(res) < max(k * s, 0.5)
    return cx, cy, r, float(np.sqrt(np.mean(res[m] ** 2))), int(m.sum())


def ray_edge(field, cx, cy, r_from, r_to, test, n=720):
    """Along n rays, walk r_from -> r_to (either direction) and return first point where test(value) holds."""
    step = 0.5 if r_to > r_from else -0.5
    rs = np.arange(r_from, r_to, step)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    X = cx + np.outer(np.cos(th), rs)
    Y = cy + np.outer(np.sin(th), rs)
    xi = np.clip(np.round(X).astype(int), 0, field.shape[1] - 1)
    yi = np.clip(np.round(Y).astype(int), 0, field.shape[0] - 1)
    hit = test(field[yi, xi])
    first = np.argmax(hit, 1)
    ok = hit.any(1)
    idx = np.arange(n)[ok]
    return X[idx, first[ok]], Y[idx, first[ok]], th[ok]


def _block_ext(a, block, nb, fn):
    h, w = a.shape
    H, W = -(-h // block), -(-w // block)
    p = np.pad(a, ((0, H * block - h), (0, W * block - w)), mode='edge')
    b = fn(fn(p.reshape(H, block, W, block), 3), 1)
    q = np.pad(b, nb, mode='edge')
    stack = [q[dy:dy + H, dx:dx + W] for dy in range(2 * nb + 1) for dx in range(2 * nb + 1)]
    b = fn(np.stack(stack), 0)
    up = np.repeat(np.repeat(b, block, 0), block, 1)[:h, :w]
    return blur(up, block)


def local_norm(l, block=12, nb=2, min_range=40.0):
    """Normalise to 0..1 between a local floor and local ceiling (adaptive threshold helper)."""
    hi = _block_ext(l, block, nb, np.max)
    lo = _block_ext(l, block, nb, np.min)
    return (l - lo) / np.maximum(hi - lo, min_range)
