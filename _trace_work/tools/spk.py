"""Speaker graphics pipeline.
stage A:  python spk.py frame <key...>   -> normalised frame image (rim radius 460 in a 1000 px square, holes axis-aligned)
stage C:  python spk.py label <key...>   -> levelled label crop + traced colour layers
build:    python spk.py build <key...>   -> SVGs + overlay pages
"""
import json, math, os, subprocess, sys
import numpy as np
from tracelib import *

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = 'C:/Src/GhostNote/IR Captures/images'
PROJ = 'C:/Src/GhostNote/IR Captures'
W = os.path.join(HERE, 'w2')
os.makedirs(W, exist_ok=True)
RN = 460.0          # rim radius in normalised units
FS = 1000           # frame image size
LS, LR = 1500, 700  # label crop size and label radius inside it


def wp(name):
    return os.path.join(W, name)


def magick(*args):
    subprocess.run(['magick', *[str(a) for a in args]], check=True)


def state(key, **upd):
    p = wp(key + '.json')
    s = json.load(open(p)) if os.path.exists(p) else {}
    if upd:
        s.update(upd)
        json.dump(s, open(p, 'w'), indent=1)
    return s


def prep(key, c):
    full = wp(key + '_full.png')
    if not os.path.exists(full):
        magick(os.path.join(SRC, c['src']), '-auto-orient', '-rotate', c.get('rot', 0), full)
        magick(full, '-resize', '33.3333%', wp(key + '_third.png'))
    return full


def srt(key, cx, cy, scale, angle, size, out, extra=()):
    """Rotate the upright photo by `angle` (deg, clockwise on screen) about (cx,cy), scale, centre in a size x size image."""
    magick(wp(key + '_full.png'), '-virtual-pixel', 'edge', '-define', f'distort:viewport={size}x{size}+0+0', '-filter', 'Lanczos',
           '-distort', 'SRT', f'{cx:.2f},{cy:.2f} {scale:.6f} {angle:.4f} {size / 2},{size / 2}', '+repage', *extra, out)


def ring_profile(img, cx, cy, r, n=1440):
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)   # clockwise from 12 o'clock
    x = np.clip(np.round(cx + r * np.sin(th)).astype(int), 0, img.shape[1] - 1)
    y = np.clip(np.round(cy - r * np.cos(th)).astype(int), 0, img.shape[0] - 1)
    return th, img[y, x]


def harmonic(th, p, n):
    c = np.sum((p - p.mean()) * np.exp(-1j * n * th)) / len(p)
    return abs(c), math.degrees(np.angle(c)) / n     # p ~ cos(n(th - phase)) -> maxima at phase + k*360/n


def wrap(a, period):
    return (a + period / 2) % period - period / 2


def radial_edge(lum, cx, cy, r0, tol, n=720):
    """Strongest radial luminance edge within r0*(1 +- tol) on each ray."""
    rs = np.arange(r0 * (1 - tol), r0 * (1 + tol), 0.5)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    X = cx + np.outer(np.cos(th), rs)
    Y = cy + np.outer(np.sin(th), rs)
    xi = np.clip(np.round(X).astype(int), 0, lum.shape[1] - 1)
    yi = np.clip(np.round(Y).astype(int), 0, lum.shape[0] - 1)
    v = lum[yi, xi]
    g = np.abs(v[:, 4:] - v[:, :-4])
    k = np.argmax(g, 1) + 2
    idx = np.arange(n)
    return X[idx, k], Y[idx, k], g[idx, k - 2]


def silhouette_r(mask_field, thr, cx, cy, rmax, n=1440, inside_low=True):
    """Outer radius of the blob on each ray (walk inwards from rmax)."""
    rs = np.arange(rmax, 20, -0.5)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    X = cx + np.outer(np.sin(th), rs)
    Y = cy - np.outer(np.cos(th), rs)
    ok = (X >= 0) & (X < mask_field.shape[1] - 1) & (Y >= 0) & (Y < mask_field.shape[0] - 1)
    xi = np.clip(np.round(X).astype(int), 0, mask_field.shape[1] - 1)
    yi = np.clip(np.round(Y).astype(int), 0, mask_field.shape[0] - 1)
    v = mask_field[yi, xi]
    hit = ((v < thr) if inside_low else (v > thr)) & ok
    # require a run of 6 samples to skip thin lines
    run = hit.copy()
    for s in range(1, 6):
        run[:, :-s] &= hit[:, s:]
    first = np.argmax(run, 1)
    return th, rs[first], run.any(1)


# ------------------------------------------------------------------ stage A
def frame_stage(key, c):
    prep(key, c)
    rgb = load_rgb(wp(key + '_third.png'))
    lum = rgb.mean(2)
    sil = c['sil']
    if sil[0] in ('dark', 'light'):
        f = blur(lum, 3.5)
        low = sil[0] == 'dark'
        m = (f < sil[1]) if low else (f > sil[1])
        ys, xs = np.nonzero(m)
        gx, gy = sil[2:4] if len(sil) > 2 else (np.median(xs), np.median(ys))
        for _ in range(3):
            th, r, ok = silhouette_r(f, sil[1], gx, gy, 520, inside_low=low)
            px, py = gx + r[ok] * np.sin(th[ok]), gy - r[ok] * np.cos(th[ok])
            gx, gy, R, rms, n = fit_circle(px, py, k=2.0)
        print(f'{key}: silhouette centre=({gx:.1f},{gy:.1f}) R={R:.1f} rms={rms:.2f} n={n}')
    elif sil[0] == 'fixed':
        gx, gy, R = sil[1:4]
    else:
        gx, gy, R = sil[1:4]
        f = blur(lum, 2.0)
        for _ in range(3):
            x, y, g = radial_edge(f, gx, gy, R, sil[4] if len(sil) > 4 else 0.04)
            gx, gy, R, rms, n = fit_circle(x, y, k=2.0)
        print(f'{key}: rim circle centre=({gx:.1f},{gy:.1f}) R={R:.1f} rms={rms:.2f} n={n}')
    # rotation from the mounting holes: guesses are given in normalised (unrotated) frame px, refined on the photo
    nh = c['holes']
    a0 = c.get('hole_a0', 0.0)
    period = 360.0 / nh
    delta, hole_r = 0.0, None
    for _pass in range(2 if c.get('centre_from_holes') else 1):
        if 'hole_rf' not in c:
            break
        f2 = blur(lum, 1.5)
        C = blur(np.abs(f2 - blur(f2, 9.0)), 1.5)
        best = (-1, 0, 0)
        ks = np.arange(nh) * period
        hs = c.get('hole_search', 12.0)
        for d in np.arange(-hs, hs + 0.01, 0.25):
            for rf in np.arange(c['hole_rf'] - c.get('hole_scan', 0.035), c['hole_rf'] + c.get('hole_scan', 0.035) + 1e-4, 0.005):
                a = np.radians(a0 + d + ks)
                x = np.round(gx + rf * R * np.sin(a)).astype(int)
                y = np.round(gy - rf * R * np.cos(a)).astype(int)
                if x.min() < 2 or y.min() < 2 or x.max() >= C.shape[1] - 2 or y.max() >= C.shape[0] - 2:
                    continue
                sc = np.sort(C[y, x])[1:].sum() if nh > 4 else C[y, x].sum()
                if sc > best[0]:
                    best = (sc, d, rf)
        _, d0, rf0 = best
        res, rad, pts = [], [], []
        w = 7
        yy, xx = np.mgrid[-w:w + 1, -w:w + 1]
        for k in ks:
            a = math.radians(a0 + d0 + k)
            xi, yi = int(round(gx + rf0 * R * math.sin(a))), int(round(gy - rf0 * R * math.cos(a)))
            patch = C[yi - w:yi + w + 1, xi - w:xi + w + 1]
            if patch.shape != (2 * w + 1, 2 * w + 1):
                continue
            dd = np.where(patch > 0.5 * patch.max(), patch, 0)
            x3, y3 = xi + (dd * xx).sum() / dd.sum(), yi + (dd * yy).sum() / dd.sum()
            pts.append((x3, y3))
            res.append(wrap(math.degrees(math.atan2(x3 - gx, -(y3 - gy))) - a0 - k, 360))
            rad.append(math.hypot(x3 - gx, y3 - gy) * RN / R)
        delta = float(np.median(res))
        hole_r = float(np.median(rad))
        print(f'   holes: coarse {d0:.2f} @ {rf0:.3f}R | residuals', ' '.join(f'{v:.2f}' for v in res), '| r', ' '.join(f'{v:.0f}' for v in rad), f'-> delta {delta:.2f}, r {hole_r:.1f}')
        if c.get('centre_from_holes') and _pass == 0:
            pa = np.array(pts)
            hx, hy, hr, hrms, _ = fit_circle(pa[:, 0], pa[:, 1], k=3.0)
            print(f'   re-centre on holes: ({gx:.1f},{gy:.1f}) -> ({hx:.1f},{hy:.1f})  hole circle r={hr:.1f} rms={hrms:.2f}')
            gx, gy = hx, hy
    if 'frame_rot' in c:
        delta = c['frame_rot']
    cx, cy, Rf = gx * 3, gy * 3, R * 3
    state(key, fcx=cx, fcy=cy, fR=Rf, fdelta=delta, hole_r=hole_r)
    out = wp(key + '_frame.png')
    srt(key, cx, cy, RN / Rf, -delta, FS, out)
    grid = ' '.join(f'line {i},0 {i},{FS} line 0,{i} {FS},{i}' for i in range(100, FS, 100))
    magick(out, '-gamma', c.get('gamma', 1.0), '-stroke', 'rgba(255,255,0,0.5)', '-strokewidth', 1, '-draw', grid,
           '-stroke', 'rgba(0,255,255,0.8)', '-fill', 'none', '-draw', f'circle 500,500 500,{500 - RN}', '-stroke', 'rgba(255,0,255,0.9)', '-draw', ' '.join(f'circle {500 + (hole_r or 440) * math.sin(math.radians(a0 + k * period)):.1f},{500 - (hole_r or 440) * math.cos(math.radians(a0 + k * period)):.1f} {500 + (hole_r or 440) * math.sin(math.radians(a0 + k * period)) + 9:.1f},{500 - (hole_r or 440) * math.cos(math.radians(a0 + k * period)):.1f}' for k in range(nh)), '-quality', 82, wp(key + '_frame_grid.jpg'))


def rot(v, deg):
    a = math.radians(deg)
    return v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)


def skew_angle(lum, r_max, span=10.0):
    """Angle (deg, clockwise) to rotate the crop so that text/line edges sit on rows and columns."""
    f = blur(lum, 1.2)
    gy, gx = np.gradient(f)
    g = np.hypot(gx, gy)
    h, w = lum.shape
    yy, xx = np.mgrid[0:h, 0:w]
    x, y = xx - w / 2, yy - h / 2
    m = (np.hypot(x, y) < r_max) & (g > np.percentile(g[np.hypot(x, y) < r_max], 88))
    x, y, wt = x[m], y[m], g[m]
    # weight by how axis-aligned the edge is not needed; use both projections
    def score(phi):
        a = math.radians(phi)
        yr = x * math.sin(a) + y * math.cos(a)
        xr = x * math.cos(a) - y * math.sin(a)
        hy = np.bincount((yr + h).astype(int), minlength=2 * h)
        hx = np.bincount((xr + w).astype(int), minlength=2 * w)
        return float((hy.astype(float) ** 2).sum()), float((hx.astype(float) ** 2).sum())
    best = None
    for step, lo, hi in ((0.5, -span, span), (0.1, None, None), (0.02, None, None)):
        if lo is None:
            lo, hi = best - 5 * step, best + 5 * step
        phis = np.arange(lo, hi + 1e-9, step)
        sc = [score(p) for p in phis]
        sy = np.array([v[0] for v in sc]); sx = np.array([v[1] for v in sc])
        tot = sy / sy.mean() + 0.5 * sx / sx.mean()
        best = float(phis[int(np.argmax(tot))])
    return best


def label_prep(key, c):
    st = state(key)
    lc = c['label']
    S = RN / st['fR']
    f2 = wp(key + '_frame2.png')
    srt(key, st['fcx'], st['fcy'], 2 * S, -st['fdelta'], 2 * FS, f2)
    lum = blur(load_rgb(f2).mean(2), 1.5)
    gx, gy, r = lc['c'][0] * 2, lc['c'][1] * 2, lc['r'] * 2
    if lc.get('fit', True):
        for _ in range(3):
            x, y, g = radial_edge(lum, gx, gy, r, lc.get('tol', 0.06))
            gx, gy, r, rms, n = fit_circle(x, y, k=2.0)
        print(f'{key}: label circle ({gx / 2:.1f},{gy / 2:.1f}) r={r / 2:.1f} rms={rms / 2:.2f} n={n}   (guess {lc["c"]}, {lc["r"]})')
    lx, ly, lr = gx / 2, gy / 2, r / 2
    v = rot(((lx - 500) / S, (ly - 500) / S), st['fdelta'])
    px, py = st['fcx'] + v[0], st['fcy'] + v[1]
    lr_full = lr / S
    out = wp(key + '_label.png')
    srt(key, px, py, LR / lr_full, -st['fdelta'], LS, out)
    if 'rot' in lc:
        eps = lc['rot']
    else:
        eps = skew_angle(load_rgb(out).mean(2), LR * lc.get('skew_r', 0.9))
    print(f'   label skew {eps:.2f} deg (relative to frame)')
    srt(key, px, py, LR / lr_full, -st['fdelta'] + eps, LS, out)
    magick(out, '-resize', '800x800', '-stroke', 'rgba(255,255,0,0.6)', '-draw', 'line 0,400 800,400 line 400,0 400,800 line 0,200 800,200 line 0,600 800,600', '-quality', 85, wp(key + '_label_view.jpg'))
    state(key, lx=lx, ly=ly, lr=lr, lpx=px, lpy=py, lr_full=lr_full, leps=eps)


def kmeans(X, K, iters=25):
    c = [X[np.argmin(((X - np.median(X, 0)) ** 2).sum(1))]]
    for _ in range(K - 1):
        d = np.min([((X - ci) ** 2).sum(1) for ci in c], 0)
        c.append(X[np.argmax(d)])
    C = np.array(c, float)
    for _ in range(iters):
        lab = ((X[:, None, :] - C[None]) ** 2).sum(2).argmin(1)
        for k in range(K):
            if (lab == k).any():
                C[k] = X[lab == k].mean(0)
    return C, np.bincount(lab, minlength=K) / len(lab)


def hexc(v):
    return '#%02x%02x%02x' % tuple(int(max(0, min(255, round(x)))) for x in v)


def v30_layers(key, c):
    """Gold foil on gloss black: adaptive luminance threshold gated by 'goldness' so glare is ignored."""
    rgb = load_rgb(wp(key + '_label.png'))
    cx = cy = LS / 2
    rb, bb_ = blur(rgb[..., 0], 1.0), blur(rgb[..., 2], 1.0)
    gold = 400 * (rb - bb_) / (rb + bb_ + 40)
    gs = blur(gold, 2.0)
    xa, ya, _ = ray_edge(gs, cx, cy, 120, 210, lambda v: v > 40)
    pcx, pcy, r_in, rms, n = fit_circle(xa, ya)
    xb, yb, thb = ray_edge(gs, pcx, pcy, 250, 150, lambda v: v > 40)
    sel = np.abs(np.sin(thb)) < 0.22
    r_out = float(np.median(np.hypot(xb[sel] - pcx, yb[sel] - pcy)))
    print(f'v30 pole ring: centre offset ({pcx - cx:.1f},{pcy - cy:.1f}) r_in={r_in:.1f} r_out={r_out:.1f} rms={rms:.2f}')
    luma = blur(rgb @ np.array([0.35, 0.5, 0.15], np.float32), 0.9)
    norm = local_norm(luma, 12, 2, 40.0) * 100
    R = radial(luma.shape, cx, cy)
    Rp = radial(luma.shape, pcx, pcy)
    field = np.where((R < LR - 3) & (blur(gold, 2.5) > 22) & (Rp > r_out + 1.5), norm, 0)
    # idealise: the left "G12" is scratched, so it is replaced by a copy of the right one (position found by correlation)
    bx0, by0, bx1, by1 = 1030, 678, 1302, 800
    blk = field[by0:by1, bx0:bx1]
    best = (-1e18, 0, 0)
    for dx in range(-850, -799, 2):
        for dy in range(-8, 9, 2):
            sc = float((blk * field[by0 + dy:by1 + dy, bx0 + dx:bx1 + dx]).sum())
            if sc > best[0]:
                best = (sc, dx, dy)
    _, dx, dy = best
    field[by0 + dy:by1 + dy, bx0 + dx:bx1 + dx] = blk
    print(f'v30: left G12 replaced by the right one, shift ({dx},{dy}) px')
    ds, npts, loops = [], 0, []
    all_loops = [lp for lp in contours(field, 50) if abs(area(lp)) >= 30]
    sgn = np.sign(area(max(all_loops, key=lambda lp: abs(area(lp)))))
    for lp in all_loops:
        ctr = lp.mean(0)
        if np.sign(area(lp)) != sgn and 1025 < ctr[0] < 1090 and 1030 < ctr[1] < 1085:      # glare holes in the "3"
            continue
        if 690 < ctr[0] < 800 and 1150 < ctr[1] < 1235 and abs(area(lp)) < 900:               # fragments of the damaged tail of the "g" (redrawn in art.py)
            continue
        q = simplify(lp, 0.4) - np.array([cx, cy])
        loops.append(q)
        npts += len(q)
        ds.append(smooth_path(q, 55.0, 4.0, 1))
    d = ''.join(ds)
    print(f'v30 gold: {len(loops)} loops, {npts} pts, {len(d) / 1024:.0f} KB')
    json.dump([dict(fill=c['label']['gold'], d=d, name='gold')], open(wp(key + '_layers.json'), 'w'))
    state(key, pole=dict(dx=pcx - cx, dy=pcy - cy, r_in=r_in, r_out=r_out))


def zone_mask(z, Rr, shape):
    mask = (Rr >= z['r'][0] * LR) & (Rr < z['r'][1] * LR)
    if 'box' in z:
        yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
        x, y = (xx - LS / 2) / LR, (yy - LS / 2) / LR
        x0, y0, x1, y1 = z['box']
        mask &= (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)
    return mask


def zone_rgb(z, rgb, mask):
    sm = np.stack([blur(rgb[..., i], z.get('pre', 0.8)) for i in range(3)], 2)
    if z.get('flat'):
        lum = sm.mean(2)
        m = mask.astype(np.float32)
        lo = blur(lum * m, z['flat']) / np.maximum(blur(m, z['flat']), 1e-3)
        sm = sm * (float(np.median(lum[mask])) / np.maximum(lo, 1.0))[..., None]
    return sm


FALSE = [(230, 40, 40), (40, 200, 60), (50, 90, 240), (240, 220, 40), (230, 60, 220), (40, 220, 230), (250, 140, 30), (255, 255, 255), (120, 120, 120), (20, 20, 20)]
FNAME = ['red', 'green', 'blue', 'yellow', 'magenta', 'cyan', 'orange', 'white', 'grey', 'black']


def label_trace(key, c, redo=False, view=False):
    from tracelib import _block_ext
    lc = c['label']
    if lc.get('special') == 'v30':
        return v30_layers(key, c)
    st = state(key)
    rgb = load_rgb(wp(key + '_label.png'))
    Rr = radial(rgb.shape[:2], LS / 2, LS / 2)
    layers = []
    for zi, z in enumerate(lc.get('zones', [])):
        mask = zone_mask(z, Rr, rgb.shape)
        if z.get('kind') == 'adapt':       # locally adaptive ink threshold (text on glitter / uneven light)
            lum = blur(rgb.mean(2), z.get('pre', 1.6))
            hi = _block_ext(lum, z.get('block', 14), 2, np.max)
            lo = _block_ext(lum, z.get('block', 14), 2, np.min)
            rng = np.maximum(hi - lo, z.get('min_range', 70.0))
            f = ((hi - lum) - 0.5 * rng) if z.get('dark', True) else ((lum - lo) - 0.5 * rng)
            f = np.where(mask, f, -60.0)
            d, npts, loops = trace(f, 0, eps=z.get('eps', 0.45), min_area=z.get('min_area', 12), offset=(LS / 2, LS / 2), dmax=3.0)
            layers.append(dict(fill=z['fill'], d=d, name='ink'))
            print(f'{key} zone {zi} adaptive ink: {len(loops)} loops, {npts} pts, {len(d) / 1024:.0f} KB')
            continue
        sm = zone_rgb(z, rgb, mask)
        kk = f'km{zi}'
        if 'seeds' in z:
            C = np.array(z['seeds'], float)
        elif kk in st and not redo and len(st[kk]) == z['k']:
            C = np.array(st[kk])
        else:
            X = sm[mask]
            X = X[np.random.RandomState(1).choice(len(X), min(40000, len(X)), replace=False)]
            C, frac = kmeans(X, z['k'])
            st = state(key, **{kk: C.tolist()})
            print(f'{key} zone {zi}: ' + '  '.join(f'[{i}] {hexc(cc)} {f * 100:.0f}%' for i, (cc, f) in enumerate(zip(C, frac))))
        D = np.stack([np.sqrt(((sm - cc) ** 2).sum(2)) for cc in C], 0)
        if view:
            lab = D.argmin(0)
            img = np.array(FALSE, np.uint8)[lab]
            img[~mask] = (60, 60, 60)
            p = wp(f'{key}_km{zi}.ppm')
            with open(p, 'wb') as fh:
                fh.write(('P6 %d %d 255 ' % (img.shape[1], img.shape[0])).encode()[:-1] + bytes([10]) + img.tobytes())
            magick(p, '-resize', '900x900', '-quality', 85, wp(f'{key}_km{zi}.jpg'))
            print(f'{key} zone {zi} view: ' + '  '.join(f'[{i}] {hexc(cc)}={FNAME[i]}' for i, cc in enumerate(C)))
        if 'map' not in z:
            continue
        names = z['map']
        order = z.get('order') or [n_ for n_ in dict.fromkeys(names) if n_ != z.get('bg')]
        for name in order:
            own = np.array([n_ == name for n_ in names])
            f = D[~own].min(0) - D[own].min(0)
            f = blur(f, z.get('blur', 0.8))
            f = np.where(mask, f, -60.0)
            d, npts, loops = trace(f, -z.get('fat', 2.0), eps=z.get('eps', 0.45), min_area=z.get('min_area', 9), offset=(LS / 2, LS / 2), dmax=3.0)
            layers.append(dict(fill=z['fills'][name], d=d, name=name))
            print(f'{key} zone {zi} {name}: {len(loops)} loops, {npts} pts, {len(d) / 1024:.0f} KB')
    if layers:
        json.dump(layers, open(wp(key + '_layers.json'), 'w'))


if __name__ == '__main__':
    from cfg import CFG
    cmd, keys = sys.argv[1], [a for a in sys.argv[2:] if not a.startswith('--')] or list(CFG)
    if cmd == 'frame':
        for k in keys:
            frame_stage(k, CFG[k])
    if cmd == 'labelprep':
        for k in keys:
            label_prep(k, CFG[k])
    if cmd == 'km':
        for k in keys:
            label_trace(k, CFG[k], redo='--redo' in sys.argv, view='--view' in sys.argv)
