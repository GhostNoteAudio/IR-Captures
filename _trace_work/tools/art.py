"""Recreated label artwork. Each function returns SVG drawn in a frame where the label radius is 1000 (origin at the label centre).
Results are cached in w2/art_<key>.svgfrag; run bld.py with --art to regenerate."""
import math, os, sys
import numpy as np
from tracelib import *
from spk import wp, HERE, LS, LR
import txt
from txt import P

ART = {}
REF = os.path.join(HERE, 'ref')


def art(key):
    def deco(fn):
        def run():
            p = wp(f'art_{key}.svgfrag')
            if os.path.exists(p) and '--art' not in sys.argv:
                return open(p, encoding='utf-8').read()
            s = fn()
            open(p, 'w', encoding='utf-8').write(s)
            print(f'   art {key}: {len(s) / 1024:.0f} KB')
            return s
        ART[key] = run
        return run
    return deco


def n(v):
    return f'{v:.1f}'.rstrip('0').rstrip('.')


def ring(r, w, col):
    return f'<circle r="{n(r)}" fill="none" stroke="{col}" stroke-width="{n(w)}"/>'


def disc_fit(dark):
    """Centre and radius of a dark disc on a light ground."""
    ys, xs = np.nonzero(dark)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    return cx, cy, ((xs.max() - xs.min()) + (ys.max() - ys.min())) / 4 + 0.5


def radial_mean(img, cx, cy, rmax):
    R = radial(img.shape, cx, cy)
    idx = np.clip(R.astype(int), 0, int(rmax) + 2)
    s = np.bincount(idx.ravel(), img.ravel(), minlength=int(rmax) + 3)
    c = np.bincount(idx.ravel(), minlength=int(rmax) + 3)
    return s / np.maximum(c, 1)


def runs(mask):
    out, start = [], None
    for i, v in enumerate(mask):
        if v and start is None:
            start = i
        if not v and start is not None:
            out.append((start, i))
            start = None
    if start is not None:
        out.append((start, len(mask)))
    return out


def trace_d(field, t, cx, cy, k, eps=0.5, min_area=6.0, dmax=3.0, corner=55.0, small=40.0, nd=1):
    """Trace field > t into path data (label frame). Specks below `small` px^2 are written as plain polygons to keep files compact."""
    ds, cnt = [], 0
    for lp in contours(field, t):
        a_ = abs(area(lp))
        if a_ < min_area:
            continue
        tiny = a_ < small
        q = simplify(lp, eps * (1.6 if tiny else 1.0))
        if len(q) < 3:
            continue
        q = (q - np.array([cx, cy])) * k
        cnt += 1
        if tiny:
            ds.append('M' + 'L'.join(f'{x:.0f} {y:.0f}' for x, y in q) + 'Z')
        else:
            ds.append(smooth_path(q, corner, dmax * k, nd))
    return ''.join(ds), cnt


# ------------------------------------------------------------------ Fane LCFR-150: from the supplied one-colour artwork
@art('lcfr')
def lcfr():
    g = load_rgb(os.path.join(REF, '1.webp')).mean(2)
    cx, cy, R = disc_fit(g < 110)
    k = 1000.0 / R
    ink = '#efede6'
    # this unit is the 8 ohm version: replace the "16" of the artwork
    g[1025:1057, 1014:1057] = 30
    prof = radial_mean(g, cx, cy, R)
    out = []
    edge = R
    for a, b in runs(prof[int(R * 0.9):int(R) - 2] > 128):       # the concentric border rings become true circles
        a, b = a + int(R * 0.9), b + int(R * 0.9)
        out.append(ring((a + b) / 2 * k, (b - a) * k, ink))
        edge = min(edge, a - 3)
    f = np.where(radial(g.shape, cx, cy) < edge, blur(g, 0.7), 0.0)
    d, cnt = trace_d(f, 128, cx, cy, k, eps=0.5, min_area=5.0, nd=0)
    out.append(P(d, ink, ' fill-rule="evenodd"'))
    out.append(P(txt.text('8', 'Lato-Light', 23.4 * k, (1051.5 - cx) * k, (1052.8 - cy) * k, 'end'), ink))
    print(f'   lcfr: disc ({cx:.1f},{cy:.1f}) R={R:.1f}, {cnt} shapes')
    return ''.join(out)


def arcpath(R, a0, a1, col, w):
    """Stroked arc on radius R from angle a0 to a1 (deg clockwise from 12 o'clock), drawn clockwise."""
    p = lambda a: (R * math.sin(math.radians(a)), -R * math.cos(math.radians(a)))
    (x0, y0), (x1, y1) = p(a0), p(a1)
    large = 1 if (a1 - a0) % 360 > 180 else 0
    return f'<path d="M{n(x0)} {n(y0)}A{n(R)} {n(R)} 0 {large} 1 {n(x1)} {n(y1)}" fill="none" stroke="{col}" stroke-width="{n(w)}"/>'


def label_px(key):
    """Levelled label photo as float RGB; label units = (px - LS/2) * 1000 / LR."""
    return load_rgb(wp(key + '_label.png'))


def box_trace(lum_field, t, box, **kw):
    """Trace a rectangular region (label units) of a label-crop field."""
    x0, y0, x1, y1 = [int(round(v * LR / 1000 + LS / 2)) for v in box]
    f = np.full(lum_field.shape, -1e3, np.float32)
    f[y0:y1, x0:x1] = lum_field[y0:y1, x0:x1]
    return trace_d(f, t, LS / 2, LS / 2, 1000.0 / LR, **kw)


# ------------------------------------------------------------------ Eminence DV-77: geometry + lettering, logotype traced
@art('dv77')
def dv77():
    ink = '#ecebe6'
    F, FB = 'Lato-Medium', 'Lato-Semibold'
    o = [ring(988, 9, ink)]
    # partial circle: thin from the logo round to the left, heavy down to 6 o'clock, thin up the right side
    Rc = 711
    o += [arcpath(Rc, -53.7, -8.3, ink, 3.2), arcpath(Rc, 180, 306.3, ink, 17), arcpath(Rc, 63.1, 180, ink, 3.2)]
    o.append(f'<path d="M-817 0H619" fill="none" stroke="{ink}" stroke-width="4.6"/>')
    # logo: rounded box, two bars and the sideways T
    S, cy = 202.0, -710.0
    u = lambda fx, fy: (n(-S / 2 + fx * S), n(cy - S / 2 + fy * S))
    o.append(f'<rect x="{n(-S / 2)}" y="{n(cy - S / 2)}" width="{n(S)}" height="{n(S)}" rx="14" fill="#151516" stroke="{ink}" stroke-width="4"/>')
    for fy0, fy1 in ((0.166, 0.254), (0.739, 0.827)):
        o.append(f'<rect x="{n(-S / 2)}" y="{n(cy - S / 2 + fy0 * S)}" width="{n(S)}" height="{n((fy1 - fy0) * S)}" fill="{ink}"/>')
    o.append(f'<rect x="{u(0.205, 0)[0]}" y="{u(0, 0.325)[1]}" width="{n(0.117 * S)}" height="{n(0.343 * S)}" fill="{ink}"/>')
    o.append(f'<rect x="{u(0.31, 0)[0]}" y="{u(0, 0.442)[1]}" width="{n(0.46 * S)}" height="{n(0.102 * S)}" fill="{ink}"/>')
    T = txt.text
    d = T('EMINENCE', FB, 71, 0, -386, 'middle', txt.fit('EMINENCE', FB, 71, 1038))
    tr = txt.fit('POWER HANDLING', F, 43, 869)
    d += T('POWER HANDLING', F, 43, -643, -43, 'start', tr) + T('RESONANCE', F, 43, -643, 81, 'start', tr)
    d += T('70W', F, 43, 421, -43, 'start', tr) + T('70Hz', F, 43, 421, 81, 'start', tr)
    d += T('DV-77', FB, 69, 0, 374, 'middle', txt.fit('DV-77', FB, 69, 671))
    s1 = 'IMPEDANCE 8 ohm'
    d += txt.arc(s1, F, 43, 886, 90.3, 'bottom', txt.fit(s1, F, 43, math.radians(49.1) * 886))
    s2 = 'DESIGNED & ASSEMBLED IN THE U.S.A'
    d += txt.arc(s2, 'Lato-Bold', 33, 862, 180.4, 'bottom', txt.fit(s2, 'Lato-Bold', 33, math.radians(79.2) * 862))
    o.append(P(d, ink))
    lum = blur(label_px('dv77').mean(2), 0.8)
    dd, cnt = box_trace(lum, 165, (-262, 410, 262, 552), eps=0.4, min_area=10, small=0)
    o.append(P(dd, ink, ' fill-rule="evenodd"'))
    return ''.join(o)


def opened(mask, px=2.0):
    """Morphological opening (approx.) of a boolean mask: removes features thinner than ~2*px."""
    m = blur(mask.astype(np.float32), px) > 0.82
    return blur(m.astype(np.float32), px) > 0.18


def lab_trace(field, t=0.0, rmax=0.985, **kw):
    """Trace a field defined on the label crop, clipped to the label disc."""
    R = radial(field.shape, LS / 2, LS / 2)
    f = np.where(R < rmax * LR, field, -1e3)
    return trace_d(f, t, LS / 2, LS / 2, 1000.0 / LR, **kw)


# ------------------------------------------------------------------ Warehouse Reaper HP: flat colour separation of the photo
@art('reaper')
def reaper():
    rgb = label_px('reaper')
    sm = np.stack([blur(rgb[..., i], 0.8) for i in range(3)], 2)
    # even out the lighting: fit a plane to the brightness of the plain cream paper and divide it out
    l0, r0 = sm.mean(2), sm[..., 0] - sm[..., 1]
    yy, xx = np.mgrid[0:LS, 0:LS]
    pm = (l0 > 172) & (r0 > 24) & (r0 < 46) & (radial(l0.shape, LS / 2, LS / 2) < 0.9 * LR)
    Amat = np.stack([np.ones(pm.sum()), xx[pm] / LS, yy[pm] / LS], 1)
    coef, *_ = np.linalg.lstsq(Amat, l0[pm], rcond=None)
    plane = coef[0] + coef[1] * xx / LS + coef[2] * yy / LS
    print('   reaper lighting plane', np.round(coef, 1))
    sm = sm * (198.0 / plane)[..., None]
    lum = sm.mean(2)
    red = sm[..., 0] - sm[..., 1]
    # "excess redness": zero anywhere on the cream-to-ink mixing line, so thin dark lines on cream are never mistaken for dark red
    ex = red - 15.0 - 0.2 * (lum - 105.0)
    CREAM, RED, MAROON, INK, BLUE, OCHRE = '#f1d58e', '#d0453a', '#8e3530', '#24252f', '#3b4f80', '#c39a55'
    o = []
    d, c1 = lab_trace(68.0 - red, rmax=0.999, eps=0.55, min_area=30, small=0)
    o.append(P(d, CREAM, ' fill-rule="evenodd"'))
    # broad mid-dark areas are printed shading (sunburst rays, shadow under the banner); thin mid-dark pixels are the edges of ink lines
    dark = (lum < 165) & (red < 65)
    ux, uy = (xx - LS / 2) * 1000.0 / LR, (yy - LS / 2) * 1000.0 / LR
    ur = np.hypot(ux, uy)
    rays = (ur > 600) & (ur < 900) & (np.abs(np.degrees(np.arctan2(ux, -uy))) < 52)                 # sunburst behind the top of the frame
    solid = ((np.abs(ux) < 700) & (uy > -300) & (uy < -60)) | (np.hypot(ux + 8.5, uy + 620) < 100) | (((ux - 8) / 235.0) ** 2 + ((uy - 352) / 150.0) ** 2 < 1)
    core = (lum < np.where(rays, 110.0, 127.0)) & (red < 40)
    shade = opened(dark & ~core, 3.0) & ~solid
    d, c2 = lab_trace(blur(shade.astype(np.float32), 1.2) - 0.5, eps=0.7, min_area=120, small=0)
    o.append(P(d, MAROON, ' fill-rule="evenodd"'))
    ink = np.where(blur(shade.astype(np.float32), 0.8) > 0.5, -20.0, np.minimum((165.0 - lum) / 2.0, (65.0 - red) / 2.0))
    d, c3 = lab_trace(ink, eps=0.45, min_area=10, small=0)
    o.append(P(d, INK, ' fill-rule="evenodd"'))
    # speaker emblems: the photo's soft shading is replaced by flat rings
    o.append(f'<ellipse cx="8" cy="330" rx="172" ry="84" fill="#4a4c57"/><ellipse cx="30" cy="380" rx="80" ry="40" fill="#2c2d37"/>')
    o.append(f'<circle cx="-8.5" cy="-620" r="62" fill="none" stroke="{OCHRE}" stroke-width="9"/><circle cx="-8.5" cy="-620" r="27" fill="none" stroke="{OCHRE}" stroke-width="7"/>')
    # the WAREHOUSE lettering is printed in blue
    ds = []
    k = 1000.0 / LR
    R = radial(ink.shape, LS / 2, LS / 2)
    for lp in contours(np.where(R < 0.985 * LR, ink, -1e3), 0.0):
        q = (lp - LS / 2) * k
        if abs(area(lp)) > 14 and q[:, 1].min() > -300 and q[:, 1].max() < -60 and q[:, 1].min() < -150 and abs(q[:, 0]).max() < 700:
            ds.append(smooth_path(simplify(lp, 0.5 / 1.0), 55.0, 3.0, 1) if False else smooth_path((simplify(lp, 0.5) - LS / 2) * k, 55.0, 3.0 * k, 1))
    o.append(P(''.join(ds), BLUE, ' fill-rule="evenodd"'))
    print(f'   reaper: cream {c1}, maroon {c2}, ink {c3}, blue {len(ds)} shapes')
    return ''.join(o)


# ------------------------------------------------------------------ Jensen Silverbird / Tornado: logo and guitar traced, all text reset
def closed(mask, px):
    """Morphological closing (approx.): fills gaps narrower than ~2*px."""
    m = blur(mask.astype(np.float32), px) > 0.12
    return blur(m.astype(np.float32), px) > 0.88


def fit_disc(lum, cx, cy, r0, tol=0.05):
    from spk import radial_edge
    for _ in range(3):
        x, y, g = radial_edge(lum, cx, cy, r0, tol)
        cx, cy, r0, rms, cnt = fit_circle(x, y, k=2.0)
    return cx, cy, r0


def ce_mark(x, y, s, col):
    """CE mark: two three-quarter rings and the bar of the E; s = letter height."""
    r, w = s / 2, s * 0.17
    c = lambda cx: f'M{n(cx + r * 0.62)} {n(y - r * 0.78)}A{n(r)} {n(r)} 0 1 0 {n(cx + r * 0.62)} {n(y + r * 0.78)}'
    return (f'<path d="{c(x - r * 1.05)}{c(x + r * 1.05)}M{n(x + r * 0.05)} {n(y)}H{n(x + r * 1.5)}" fill="none" stroke="{col}" stroke-width="{n(w)}"/>')


def bin_mark(x, y, s, col):
    """Crossed-out wheeled bin; s = overall height."""
    h, w = s / 2, s * 0.36
    lw = s * 0.07
    return (f'<g fill="none" stroke="{col}" stroke-width="{n(lw)}" stroke-linejoin="round" stroke-linecap="round">'
            f'<path d="M{n(x - w)} {n(y - h * 0.55)}H{n(x + w)}M{n(x - w * 0.82)} {n(y - h * 0.55)}L{n(x - w * 0.6)} {n(y + h * 0.6)}H{n(x + w * 0.6)}L{n(x + w * 0.82)} {n(y - h * 0.55)}'
            f'M{n(x - w * 0.35)} {n(y - h * 0.55)}V{n(y - h * 0.8)}H{n(x + w * 0.35)}V{n(y - h * 0.55)}"/>'
            f'<circle cx="{n(x + w * 0.45)}" cy="{n(y + h * 0.78)}" r="{n(s * 0.06)}"/>'
            f'<path d="M{n(x - w * 1.15)} {n(y - h)}L{n(x + w * 1.15)} {n(y + h)}M{n(x + w * 1.15)} {n(y - h)}L{n(x - w * 1.15)} {n(y + h)}"/></g>')


def jensen(key, p):
    rgb = label_px(key)
    lum = blur(rgb.mean(2), 1.0)
    V = LS / 1100.0                                   # measurements below were taken on an 1100 px view of the crop
    cx, cy, rin = fit_disc(blur(rgb.mean(2), 2.0), p['c'][0] * V, p['c'][1] * V, p['rin'] * V)
    k = 1000.0 / LR
    print(f'   {key}: inner disc centre ({cx:.1f},{cy:.1f}) r={rin * k:.0f}u')
    U = lambda vx, vy: ((vx * V - cx) * k, (vy * V - cy) * k)
    Rin = p.get('Rin') or round(rin * k)
    R = radial(lum.shape, cx, cy)
    inside = R < rin - 4
    o = [f'<circle r="{Rin}" fill="{p["bg"]}"/>']
    # guitar body = the striped area. Plain background is whatever can be seen from the right, top or bottom of the disc
    # without crossing a stripe; the logo and name are masked out first so they do not count as stripes.
    raw = rgb.mean(2)
    con = blur(np.abs(blur(raw, 1.5) - blur(raw, 9.0)), 7.0)
    stripe = (con > p.get('con', 7.0)) & (R < rin - 14)
    boxes = [[int(round(v * V)) for v in bx] for bx in (p['logo'], p['namebox'])]
    for x0, y0, x1, y1 in boxes:
        stripe[y0:y1, x0:x1] = False
    xx_ = np.arange(LS)[None, :]
    seen = (np.cumsum(stripe[:, ::-1], 1)[:, ::-1] == 0) | ((np.cumsum(stripe, 0) == 0) & (xx_ > p['notch'] * V))
    body = inside & ~seen
    body |= inside & (R > rin - 34) & (blur(body.astype(np.float32), 12.0) > 0.15) & (xx_ < p['notch'] * V)      # run the body out to the edge of the disc
    for x0, y0, x1, y1 in boxes:            # rows hidden by lettering: carry the outline straight across
        ya, yb = y0 - 4, y1 + 4
        ea, eb = np.nonzero(body[ya])[0].max(), np.nonzero(body[yb])[0].max()
        for y in range(ya, yb + 1):
            e = int(round(ea + (eb - ea) * (y - ya) / (yb - ya)))
            body[y, :e] = inside[y, :e]
    bf = np.where(R < rin - 2, blur(body.astype(np.float32), 5.0) - 0.5, -1.0)
    d, c1 = trace_d(bf, 0.0, cx, cy, k, eps=0.8, min_area=4000, dmax=10.0, corner=80.0, small=0)
    o.append(f'<clipPath id="disc-{key}"><circle r="{Rin}"/></clipPath><g clip-path="url(#disc-{key})">')
    o.append(P(d, p['body'], ' fill-rule="evenodd"'))
    # light stripes inside the body: brighter than the midpoint of their surroundings; white lettering is blanked first
    from tracelib import _block_ext
    white = blur((raw > p.get('white', 205)).astype(np.float32), 4.0) > 0.04
    r2 = np.where(white, np.nan, blur(raw, 1.0))
    r2 = np.where(white, np.nanpercentile(r2[inside], 25), r2)
    mid = (_block_ext(r2, 18, 2, np.max) + _block_ext(r2, 18, 2, np.min)) / 2
    core = blur(body.astype(np.float32), p.get('edge', 4.0)) > 0.9
    lt = np.where(core & ~white, r2 - mid, -30.0)
    x0, y0, x1, y1 = [int(round(v * V)) for v in p['plate']]
    lt[y0 - 6:y1 + 6, x0 - 6:x1 + 6] = -30.0
    d, c2 = trace_d(blur(lt, 0.8), 0.0, cx, cy, k, eps=0.6, min_area=220, dmax=5.0, small=0)
    o.append(P(d, p['stripe'], ' fill-rule="evenodd"'))
    o.append('</g>')
    # type plate, logo, lettering
    (px0, py0), (px1, py1) = U(*p['plate'][:2]), U(*p['plate'][2:])
    o.append(f'<rect x="{n(px0)}" y="{n(py0)}" width="{n(px1 - px0)}" height="{n(py1 - py0)}" rx="38" fill="{p["platefill"]}"/>')
    lx0, ly0, lx1, ly1 = [int(round(v * V)) for v in p['logo']]
    wf = np.full(lum.shape, -1e3, np.float32)
    wf[ly0:ly1, lx0:lx1] = lum[ly0:ly1, lx0:lx1]
    d, c3 = trace_d(wf, p.get('white', 205), cx, cy, k, eps=0.4, min_area=14, small=0)
    o.append(P(d, '#f6f6f3', ' fill-rule="evenodd"'))
    DIN, DINB = 'Bahnschrift', 'Bahnschrift@13'
    T = txt.text
    sx = p.get('name_sx', 1.14)
    d = T(p['name'], DINB, p['name_cap'], 0, U(0, p['name_y'])[1], 'middle', txt.fit(p['name'], DINB, p['name_cap'], p['name_w'] / sx), sx=sx)
    o.append(P(d, '#f6f6f3'))
    d = ''
    for s, vy, w in p['model']:
        d += T(s, DIN, p['model_cap'], 0, U(0, vy)[1], 'middle', txt.fit(s, DIN, p['model_cap'], w))
    o.append(P(d, p['modelfill']))
    cap, mid = p['ring_cap'], p['ring_mid']
    top, bot = 'JENSEN INDUSTRIES  •  SPEAKERS DIVISION', 'jensenspeakers.audio  •  MADE IN ITALY  •  RoHS COMPLIANT'
    d = txt.arc(top, DIN, cap, mid - cap / 2, 0, 'top', txt.fit(top, DIN, cap, math.radians(p['top_span']) * (mid - cap / 2)))
    d += txt.arc(bot, DIN, cap, mid + cap / 2, p.get('bot_at', 180), 'bottom', txt.fit(bot, DIN, cap, math.radians(p['bot_span']) * (mid + cap / 2)))
    o.append(P(d, p['ringink']))
    o.append(ce_mark(-mid, 0, cap * 0.95, p['ringink']) + bin_mark(mid, 0, cap * 1.25, p['ringink']))
    print(f'   {key}: body {c1}, stripes {c2}, logo {c3} shapes')
    return ''.join(o)


@art('silverbird')
def silverbird():
    return jensen('silverbird', dict(
        c=(554, 547), rin=366, bg='#a9aaaa', body='#77787a', stripe='#b6b7b5', platefill='#66676a', modelfill='#38393c', ringink='#4a4b4d',
        plate=(430, 652, 692, 748), logo=(305, 390, 835, 562), namebox=(418, 568, 712, 620), notch=462,
        name='SILVERBIRD', name_cap=72, name_y=612, name_w=545, model=[('C 12/70 SB 8Ω', 700, 350), ('32023', 733, 132)], model_cap=36,
        ring_cap=58, ring_mid=795, top_span=123.5, bot_span=139))


@art('tornado')
def tornado():
    return jensen('tornado', dict(
        c=(551, 545), rin=400, bg='#8492bf', body='#35459a', stripe='#8f9ccb', edge=9.0, bot_at=183.2, platefill='#33418f', modelfill='#e9ebf3', ringink='#3f4147',
        plate=(415, 655, 700, 757), logo=(258, 352, 885, 548), namebox=(405, 566, 698, 624), notch=588,
        name='TORNADO', name_cap=82, name_y=617, name_w=571, model=[('N 12/100 TR S.E. 8Ω', 699, 396), ('06925', 738, 125)], model_cap=30,
        ring_cap=68, ring_mid=890, top_span=137.2, bot_span=149))


# ------------------------------------------------------------------ Jensen CH 12/35: geometry + reset text, JENSEN logotype traced
@art('c1235')
def c1235():
    BLUE, NAVY, PALE, INK = '#2f97e2', '#1c2233', '#b4ecf4', '#2a2b30'
    o = ['<clipPath id="ch-top"><rect x="-1000" y="-1000" width="2000" height="910"/></clipPath>',
         f'<circle cy="-70" r="919" fill="{BLUE}" clip-path="url(#ch-top)"/>']
    s = 'JENSEN  MUSIC INDUSTRIES'
    o.append(f'<g transform="translate(0 -70)">{P(txt.arc(s, "Arial", 47, 797, 0, "top", txt.fit(s, "Arial", 47, math.radians(75) * 797)), NAVY)}</g>')
    s = 'CH 12/35 8Ω'
    o.append(P(txt.text(s, 'Bahnschrift', 81, 0, -540, 'middle', txt.fit(s, 'Bahnschrift', 81, 497 / 0.8), sx=0.8), PALE))
    lum = blur(label_px('c1235').mean(2), 0.8)
    V = LS / 1000.0
    d, cnt = box_trace(-lum, -100.0, [(v * V - LS / 2) * 1000 / LR for v in (150, 300, 875, 450)], eps=0.4, min_area=10, small=0)
    o.append(P(d, NAVY, ' fill-rule="evenodd"'))
    T = txt.text
    s = 'SPECIAL DESIGN'
    d = T(s, 'Arial-Bold', 47, 0, 26, 'middle', txt.fit(s, 'Arial-Bold', 47, 1505))
    for s, y, w in (('Made Especially for', 574, 583), ('Electronic Musical Instrument', 651, 883), ('reproduction', 724, 381)):
        d += T(s, 'Arial-Bold', 46, 0, y, 'middle', txt.fit(s, 'Arial-Bold', 46, w))
    s = 'MADE IN ITALY'
    d += txt.arc(s, 'Arial', 43, 874, 180, 'bottom', txt.fit(s, 'Arial', 43, math.radians(41.6) * 874))
    o.append(P(d, INK))
    return ''.join(o)


def adaptive(lum, block=14, min_range=60.0, fallback=125.0):
    """lum minus the local midpoint between dark and light (falls back to a fixed level where there is no contrast)."""
    from tracelib import _block_ext
    hi, lo = _block_ext(lum, block, 2, np.max), _block_ext(lum, block, 2, np.min)
    return np.where(hi - lo > min_range, lum - (hi + lo) / 2, lum - fallback)


# ------------------------------------------------------------------ Hesu Demon: one-colour engraving, traced at full resolution
@art('hesu')
def hesu():
    lum = label_px('hesu').mean(2)
    f = adaptive(blur(lum, 0.75), 12, 55.0, 128.0)
    d, cnt = lab_trace(f, 0.0, rmax=0.992, eps=0.45, min_area=7.0, small=36.0, nd=0)
    print(f'   hesu: {cnt} shapes')
    return P(d, '#e6d6c3', ' fill-rule="evenodd"')


def view_box(vbox, view=1100.0):
    """Box given on a `view` px rendering of the label crop -> crop pixel indices."""
    return [int(round(v * LS / view)) for v in vbox]


def boxed(field, vbox, fill=-1e3, view=1100.0):
    x0, y0, x1, y1 = view_box(vbox, view)
    f = np.full(field.shape, fill, np.float32)
    f[y0:y1, x0:x1] = field[y0:y1, x0:x1]
    return f


# ------------------------------------------------------------------ Peavey Blue Marvel: logos traced, all text reset, no wear
@art('bluemarvel')
def bluemarvel():
    rgb = label_px('bluemarvel')
    sm = np.stack([blur(rgb[..., i], 0.8) for i in range(3)], 2)
    k = 1000.0 / LR
    u = lambda v: (v - 550.0) * LS / 1100.0 * k
    WHITE, CYAN = '#f3f6f6', '#35a9ee'
    o = []
    wmin = sm.min(2)                                        # white = all channels high
    d, c1 = trace_d(np.where(radial(wmin.shape, LS / 2, LS / 2) < 0.8 * LR, boxed(blur(wmin, 0.6), (365, 130, 750, 340)), -1e3), 188.0, LS / 2, LS / 2, k, eps=0.45, min_area=28, small=0)
    o.append(P(d, WHITE, ' fill-rule="evenodd"'))
    # BLUE: cyan outline (green channel separates it from both the navy and the blue part of the background)
    g = adaptive(sm[..., 1], 16, 45.0, 400.0)
    g = np.where(sm[..., 0] > 150, -50.0, g)                # white chips are not cyan
    d, c2 = trace_d(boxed(g, (250, 372, 850, 556)), 0.0, LS / 2, LS / 2, k, eps=0.5, min_area=260, dmax=4.0, small=0)
    o.append(P(d, CYAN, ' fill-rule="evenodd"'))
    # MARVEL: white outline
    w = adaptive(wmin, 16, 45.0, 400.0)
    d, c3 = trace_d(boxed(w, (170, 556, 945, 738)), 0.0, LS / 2, LS / 2, k, eps=0.5, min_area=260, dmax=4.0, small=0)
    o.append(P(d, WHITE, ' fill-rule="evenodd"'))
    T = txt.text
    d = ''
    for s, font, x0, x1, base in (('PRO PERFORMANCE RATED', 'Lato-Heavy', 257, 865, 803), ('8 OHMS', 'Lato-Heavy', 462, 663, 875), ('70777104', 'Lato-Medium', 468, 658, 945)):
        d += T(s, font, 58, u((x0 + x1) / 2), u(base), 'middle', txt.fit(s, font, 58, (x1 - x0) * LS / 1100.0 * k / 1.12), sx=1.12)
    R, cap, F = 872, 54, 'Lato-Medium'
    for s, a0, a1 in (('MAX-KOTE VOICE COIL CONSTRUCTION', 7.4, 100.4), ('PERMA FLUX MAGNET ASSEMBLY', 109.5, 186.5), ('SPECIALLY VOICED IN MISSISSIPPI, BIRTHPLACE OF AMERICAN MUSIC', 195.2, 357.2)):
        d += txt.arc(s, F, cap, R, (a0 + a1) / 2, 'top', txt.fit(s, F, cap, math.radians(a1 - a0) * R))
    o.append(P(d, WHITE))
    for a, col in ((2.3, CYAN), (105.0, WHITE), (190.8, WHITE)):
        x, y = (R + cap / 2) * math.sin(math.radians(a)), -(R + cap / 2) * math.cos(math.radians(a))
        o.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="19" fill="{col}"/>')
    print(f'   bluemarvel: logo {c1}, BLUE {c2}, MARVEL {c3} shapes')
    return ''.join(o)


# ------------------------------------------------------------------ Peavey Sheffield "Triple XXX"
@art('sheffield')
def sheffield():
    rgb = label_px('sheffield')
    lum = blur(rgb.mean(2), 0.8)
    k = 1000.0 / LR
    S = LS / 1100.0
    u = lambda v: (v - 550.0) * S * k
    BLACK, GREY, SILVER = '#151516', '#7b7c80', '#d4d7da'
    yy, xx = np.mgrid[0:LS, 0:LS]
    vx, vy = xx / S, yy / S                                  # coordinates on the 1100 px view
    R = radial(lum.shape, LS / 2, LS / 2)
    ecx, ecy, erx, ery = 550.0, 595.0, 456.0, 118.0          # the oval
    ell = lambda g: ((vx - ecx) / (erx - g)) ** 2 + ((vy - ecy) / (ery - g)) ** 2
    inside = R < 0.895 * LR
    o = []
    # even out the lighting: fit a smooth surface to the plain background and scale it to a constant level
    raw = lum.copy()
    X, Y = (xx / LS - 0.5).ravel(), (yy / LS - 0.5).ravel()
    basis = np.stack([np.ones_like(X), X, Y, X * X, X * Y, Y * Y], 1)
    sel = (inside & (ell(-25) > 1) & (lum > np.percentile(lum[inside], 62))).ravel()
    for _ in range(3):
        coef, *_ = np.linalg.lstsq(basis[sel][::7], lum.ravel()[sel][::7], rcond=None)
        surf = (basis @ coef).reshape(lum.shape)
        sel = (inside & (ell(-25) > 1) & (np.abs(lum - surf) < 9)).ravel()
    lum = lum * (165.0 / np.maximum(surf, 60.0))
    print('   sheffield background level before/after:', np.round(np.percentile(surf[inside], [2, 50, 98])), np.round(np.percentile(lum[inside], [60, 75, 90])))
    # --- black: logo, the two figures, "Sheffield"; the oval is drawn as a true ellipse afterwards
    # the grey pattern ink gets as dark as the logo towards the bottom of the photo, so black is picked per area
    f = np.full(lum.shape, -50.0, np.float32)
    for bx, thr in (((400, 110, 680, 255), 84.0), ((270, 255, 860, 520), 70.0), ((412, 862, 612, 912), 48.0)):
        x0, y0, x1, y1 = [int(v * S) for v in bx]
        f[y0:y1, x0:x1] = thr - lum[y0:y1, x0:x1]
    f = np.where(ell(6) < 1, 40.0, f)
    f = np.where(inside, f, -50.0)
    loops = [lp for lp in contours(f, 0.0) if abs(area(lp)) > 30]
    big = max(loops, key=lambda lp: abs(area(lp)))
    sgn = np.sign(area(big))
    ds = []
    blackmask_src = f > 0
    for lp in loops:
        c = lp.mean(0) / S
        hole = np.sign(area(lp)) != sgn
        if hole and 280 < c[0] < 850 and 280 < c[1] < 500 and abs(area(lp)) < 3500:   # reflections inside the figures
            continue
        if not hole and abs(area(lp)) < 60 and not (400 < c[0] < 620 and 850 < c[1] < 915):                    # stray specks
            continue
        ds.append(smooth_path((simplify(lp, 0.45) - LS / 2) * k, 55.0, 3.0 * k, 1))
    # --- grey pattern: mid tones, kept clear of everything black
    near_black = blur((f > 0).astype(np.float32), 4.0) > 0.03
    grey = (lum < 136) & ~near_black & (ell(-10) > 1) & inside
    for bx in ((270, 918, 840, 1005), (370, 866, 755, 914), (875, 675, 935, 716)):
        x0, y0, x1, y1 = [int(v * S) for v in bx]
        grey[y0:y1, x0:x1] &= (blur(lum, 2.0)[y0:y1, x0:x1] > 50)
    grey = opened(grey, 2.0)
    d, c2 = lab_trace(blur(grey.astype(np.float32), 1.2) - 0.5, rmax=0.9, eps=0.55, min_area=90, small=0, dmax=4.0)
    o.append(P(d, GREY, ' fill-rule="evenodd"'))
    o.append(P(''.join(ds), BLACK, ' fill-rule="evenodd"'))
    # --- oval with silver linework
    ex, ey = u(ecx), u(ecy)
    o.append(f'<ellipse cx="{n(ex)}" cy="{n(ey)}" rx="{n(erx * S * k)}" ry="{n(ery * S * k)}" fill="{BLACK}"/>')
    o.append(f'<ellipse cx="{n(ex)}" cy="{n(ey)}" rx="{n((erx - 13) * S * k)}" ry="{n((ery - 13) * S * k)}" fill="none" stroke="{SILVER}" stroke-width="7"/>')
    # --- silver XXX outline and TRIPLE lettering: drawn from measurements of the photo, not traced (this unit's print is scuffed
    #     and glossy, and a trace reproduces every scuff). All numbers are in the 1100 px view; the artwork is symmetric about (XC, YC).
    XC, YC = 552.6, 592.8
    HT, W_, TIP = 74.6, 357.0, 269.6            # half height to the top/bottom lines, half width at the corners, at the side notches
    NX, NHW, ND = (-229.4, 0.0, 229.4), 28.0, 30.0   # the three V notches: centre x, half width, depth
    DCX, DHW, DHH = 114.7, 74.5, 71.0           # the two diamonds: centre x offset, half width, half height
    LW = 5.4 * S * k                            # line width
    pt = lambda x, y: f'{n(u(XC + x))} {n(u(YC + y))}'
    top = [(-W_, -HT)]
    for nx in NX:
        top += [(nx - NHW, -HT), (nx, -HT + ND), (nx + NHW, -HT)]
    top += [(W_, -HT), (TIP, 0.0)]
    ring = top + [(-x, -y) for x, y in top]      # the lower half is the upper half turned half a turn
    dl = 'M' + 'L'.join(pt(x, y) for x, y in ring) + 'Z'
    for sx in (-1, 1):
        dl += 'M' + 'L'.join(pt(sx * DCX + x, y) for x, y in ((0, -DHH), (DHW, 0), (0, DHH), (-DHW, 0))) + 'Z'
    # the outline's corners run just past the oval on the label, so it is clipped to the oval
    o.append(f'<clipPath id="xxx-oval"><ellipse cx="{n(ex)}" cy="{n(ey)}" rx="{n((erx - 4) * S * k)}" ry="{n((ery - 4) * S * k)}"/></clipPath>')
    o.append(f'<path d="{dl}" fill="none" stroke="{SILVER}" stroke-width="{n(LW)}" stroke-linejoin="miter" stroke-miterlimit="6" clip-path="url(#xxx-oval)"/>')

    # letters: upright outlines (x along the baseline, h above it), then slanted
    YB, SL, H_ = 627.9, 0.355, 69.2             # baseline, slant, letter height
    BAR, STEM = 10.2, 25.0                      # thickness of the horizontal bars and of the stems
    M0, M1 = 32.2, 42.4                         # the middle bar

    def glyph(pts):
        return 'M' + 'L'.join(f'{n(u(x + SL * h))} {n(u(YB - h))}' for x, h in pts) + 'Z'

    def arc(cx_, ch, r, a0, a1, steps=14):
        return [(cx_ + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)), ch + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps))) for i in range(steps + 1)]

    def bowl(x0):
        """Stem with the open bowl of the P and R: x0 = left edge of the stem."""
        x1 = x0 + STEM
        ac, ro, ri = x1 + 57.8, (H_ - M0) / 2, (H_ - BAR - M1) / 2
        mid = (H_ + M0) / 2
        return ([(x0, 0), (x0, H_)] + arc(ac, mid, ro, 90, -90) + [(x1 + 9.0, M0), (x1 + 20.0, M1)]
                + arc(ac - 2.0, mid, ri, -90, 90) + [(x1, H_ - BAR), (x1, 0)])

    glyphs = [
        [(251.4, H_), (349.7, H_), (349.7, H_ - BAR), (314.4, H_ - BAR), (314.4, 0), (289.4, 0), (289.4, H_ - BAR), (251.4, H_ - BAR)],      # T
        bowl(366.6),                                                                                                                # R
        [(366.6 + STEM + 9.0, M0), (366.6 + STEM + 29.5, M0), (470.2, 0), (448.8, 0)],                                               #   its leg
        [(491.6, 0), (491.6, H_), (491.6 + STEM, H_), (491.6 + STEM, 0)],                                                           # I
        bowl(540.5),                                                                                                                # P
        [(662.2, H_), (662.2 + STEM, H_), (662.2 + STEM, BAR), (736.8, BAR), (736.8, 0), (662.2, 0)],                                 # L
        [(741.6, H_), (810.8, H_), (810.8, H_ - BAR), (741.6 + STEM, H_ - BAR), (741.6 + STEM, M1), (802.9, M1), (802.9, M0),
         (741.6 + STEM, M0), (741.6 + STEM, BAR), (810.8, BAR), (810.8, 0), (741.6, 0)],                                             # E
    ]
    o.append(''.join(P(glyph(g_), SILVER) for g_ in glyphs))
    c3 = len(glyphs)
    T = txt.text
    AB = 'Arial-Bold'
    d = ''
    for s, x, y, w in (('MADE IN', 188, 586, 103), ('U.S.A.', 188, 613, 67), ('16', 921, 586, 28), ('OHMS', 921, 613, 76)):
        d += T(s, AB, 33, u(x), u(y), 'middle', txt.fit(s, AB, 33, w * S * k))
    o.append(P(d, SILVER))
    d = T('A', AB, 31, u(393), u(900), 'middle') + T('SPEAKER', AB, 31, u(678), u(900), 'middle', txt.fit('SPEAKER', AB, 31, 120 * S * k))
    d += T('TM', AB, 27, u(903), u(703), 'middle')
    s = 'PEAVEY ELECTRONICS CORP. MERIDIAN, MS'
    d += txt.arc(s, AB, 40, 884, 179.5, 'bottom', txt.fit(s, AB, 40, math.radians(72.4) * 884))
    o.append(P(d, BLACK))
    print(f'   sheffield: black {len(ds)}, grey {c2}, silver {c3} shapes')
    return ''.join(o)


# ------------------------------------------------------------------ Eminence Karnivore: artwork separated by colour, small type reset
@art('karnivore')
def karnivore():
    rgb = label_px('karnivore')
    k = 1000.0 / LR
    r_, g_, b_ = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    V = lambda v: (v * LS / 900.0 - LS / 2) * k                 # the 900 px label view -> label units
    RED_D, RED_L, YELLOW, WHITE = '#8e1518', '#e0251d', '#f4e736', '#f6f5f1'
    o = []
    # small type is set again below, so it is kept out of the traces (boxes in the 900 px view)
    typ = np.zeros(rgb.shape[:2], bool)
    for x0, y0, x1, y1 in ((262, 546, 668, 648), (340, 722, 590, 770)):
        typ[int(y0 * LS / 900):int(y1 * LS / 900), int(x0 * LS / 900):int(x1 * LS / 900)] = True
    yellow = blur(np.minimum(r_, g_) - b_, 0.8)
    white = blur(rgb.min(2), 0.8)
    red = blur(r_ - np.maximum(g_, b_), 0.9)
    # the forest: every red area, with the brighter reds on top; the lettering sits on it, so red runs on underneath the letters
    under = (blur(((yellow > 70) | (white > 150)).astype(np.float32), 3.0) > 0.25)
    near_red = blur((red > 60).astype(np.float32), 9.0) > 0.42
    redf = np.where(under & near_red, 60.0, red - 52.0)
    # behind the small type the red is estimated from the pixels between the letters, so the text leaves no holes and no box
    letters = blur(((white > 115) | (yellow > 55)).astype(np.float32), 1.6) > 0.08
    wgt = (~letters).astype(np.float32)
    est = blur(red * wgt, 4.0) / np.maximum(blur(wgt, 4.0), 0.05)
    redf = np.where(typ, est - 52.0, redf)
    redf[int(700 * LS / 900):] = -60.0                          # below the artwork there is only a reflection of the frame
    d, c1 = lab_trace(redf, rmax=0.925, eps=0.6, min_area=22, small=0, dmax=3.0)
    o.append(P(d, RED_D, ' fill-rule="evenodd"'))
    est_r = blur(r_ * wgt, 4.0) / np.maximum(blur(wgt, 4.0), 0.05)
    bright = np.where(under, -60.0, np.minimum(red - 52.0, blur(r_, 0.9) - 172.0))
    bright = np.where(typ, np.minimum(est - 52.0, est_r - 172.0), bright)
    d, c2 = lab_trace(bright, rmax=0.925, eps=0.6, min_area=30, small=0, dmax=3.0)
    o.append(P(d, RED_L, ' fill-rule="evenodd"'))
    # lettering: KARNIVORE (yellow), THE and the crown (white)
    d, c3 = lab_trace(np.where(typ, -60.0, yellow - 80.0), rmax=0.925, eps=0.5, min_area=14, small=0, dmax=3.0)
    o.append(P(d, YELLOW, ' fill-rule="evenodd"'))
    d, c4 = lab_trace(np.where(typ, -60.0, white - 150.0), rmax=0.925, eps=0.45, min_area=20, small=0, dmax=2.5)
    o.append(P(d, WHITE, ' fill-rule="evenodd"'))
    # small type, reset
    T = txt.text
    VB = 'Verdana-Bold'
    cap1, cap2 = 15.5 * LS / 900.0 * k, 14.5 * LS / 900.0 * k
    w = lambda a, b: (b - a) * LS / 900.0 * k
    d = T('TOTAL DARKNESS, TOTAL KARNAGE', VB, cap1, V(465), V(572), 'middle', txt.fit('TOTAL DARKNESS, TOTAL KARNAGE', VB, cap1, w(283, 647)))
    d += T('BROUGHT TO YOU BY', VB, cap2, V(478.5), V(614), 'middle', txt.fit('BROUGHT TO YOU BY', VB, cap2, w(370, 587)))
    d += T('AND', VB, cap2, V(567.5), V(637.5), 'middle', txt.fit('AND', VB, cap2, w(547, 588)))
    o.append(P(d, WHITE))
    o.append(P(T('KRISTIAN KOHLE', VB, cap2, V(449), V(637.5), 'middle', txt.fit('KRISTIAN KOHLE', VB, cap2, w(357, 541))), YELLOW))
    SERIF = 'Times-New-Roman'
    capE = 27.0 * LS / 900.0 * k
    d = T('EMINENCE', SERIF, capE, V(459), V(757), 'middle', txt.fit('EMINENCE', SERIF, capE, w(358, 560)))
    d += T('®', 'Arial', capE * 0.26, V(569), V(737), 'middle')
    o.append(P(d, WHITE))
    print(f'   karnivore: red {c1}, bright {c2}, yellow {c3}, white {c4} shapes')
    return ''.join(o)


# ------------------------------------------------------------------ Celestion Vintage 30: the tail of the "g" is lost in glare on the photo, so it is redrawn
@art('v30')
def v30():
    lr = 240.91
    pts = [(405, 112), (500, 92), (474, 165), (432, 236), (368, 288), (262, 316), (284, 258), (346, 204), (392, 152)]     # measured on a 9x enlargement
    q = [(((630 + x / 3) / 3 - 250) * 1000 / lr, ((1120 + y / 3) / 3 - 250) * 1000 / lr) for x, y in pts]
    return P(smooth_path(np.array(q), 100.0, 14.0, 1), '#d8b978')
