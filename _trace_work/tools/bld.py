"""Assemble housing + label into SVGs.  python bld.py [keys...]
Housings are fully parametric: every cutout, hole and rib is generated from radii and angles and replicated by rotation,
so all repeats are identical and the drawing is symmetric by construction."""
import json, math, os, sys
import numpy as np
from tracelib import *
from spk import wp, magick, state, RN, FS, LS, LR, PROJ

INK = '#1b1a17'
GATTR = f'stroke="{INK}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"'
THIN = 'stroke-width="1.3"'
Q = '"'


def A(cls):
    """Presentation attributes for the old class names (no CSS, so the files render the same everywhere)."""
    out = []
    for c in (cls or '').split():
        out.append({'thin': THIN, 'soft': 'stroke-opacity=".4"', 'ns': 'stroke="none"'}[c])
    return (' ' + ' '.join(out)) if out else ''


def n(v):
    return f'{v:.1f}'.rstrip('0').rstrip('.')


def pol(r, deg):
    a = math.radians(deg)
    return r * math.sin(a), -r * math.cos(a)


# ---------------------------------------------------------------- windows
def gwin(r0, r1, a0, a1, cr=14, sag=0.0, cri=None, sagi=0.0):
    """Symmetric window on the 12 o'clock axis.
    Inner edge: arc through radius r0 on the axis, corners at half-angle a0.  Outer edge: arc through r1 on the axis, corners at half-angle a1
    and radius r1 - sag (sag > 0 makes the outer edge more curved than the rim).  Straight sides, corners rounded with radius cr (cri inside)."""
    cri = cr if cri is None else cri

    def edge(rax, sg, a):
        rc = rax - sg
        ca = math.cos(math.radians(a))
        c = (rax * rax - rc * rc) / (2 * (rax - rc * ca)) if sg else 0.0
        rho = rax - c
        C = np.array(pol(rc, a))
        phi = math.asin(min(1.0, C[0] / rho))
        return c, rho, C, phi

    def on(c, rho, phi):
        return np.array([rho * math.sin(phi), -c - rho * math.cos(phi)])

    co, ro, CO, pho = edge(r1, sag, a1)
    ci, ri, CI, phi_ = edge(r0, sagi, a0)
    side = (CI - CO) / np.hypot(*(CI - CO))
    P1 = on(co, ro, pho - cr / ro)
    P2 = CO + side * cr
    P3 = CI - side * cri
    P4 = on(ci, ri, phi_ - cri / ri)
    m = lambda p: np.array([-p[0], p[1]])
    f = lambda p: f'{n(p[0])} {n(p[1])}'
    h = lambda p, c: p + (c - p) * 0.6
    return (f'M{f(m(P1))}A{n(ro)} {n(ro)} 0 0 1 {f(P1)}C{f(h(P1, CO))} {f(h(P2, CO))} {f(P2)}L{f(P3)}C{f(h(P3, CI))} {f(h(P4, CI))} {f(P4)}'
            f'A{n(ri)} {n(ri)} 0 0 0 {f(m(P4))}C{f(h(m(P4), m(CI)))} {f(h(m(P3), m(CI)))} {f(m(P3))}L{f(m(P2))}C{f(h(m(P2), m(CO)))} {f(h(m(P1), m(CO)))} {f(m(P1))}Z')


def windows_svg(c, fill):
    out = []
    for spec in c.get('win', {}).get('shapes', []):
        r0, r1, a0, a1, cr = spec['p']
        kw = dict(sag=spec.get('sag', 0.0), cri=spec.get('cri'), sagi=spec.get('sagi', 0.0))
        if spec.get('lip'):          # rolled / flanged edge around the opening
            g, lf = spec['lip']
            kl = dict(kw, cri=(kw['cri'] if kw['cri'] is not None else cr) + g)
            dl = gwin(r0 - g, r1 + g, a0 + math.degrees(g / r0), a1 + math.degrees(g / r1), cr + g, **kl)
            out += [f'<path transform="rotate({a})" d="{dl}" fill="{lf}" {THIN}/>' for a in spec['at']]
        d = gwin(r0, r1, a0, a1, cr, **kw)
        out += [f'<path transform="rotate({a})" d="{d}" fill="{spec.get("fill", fill)}"/>' for a in spec['at']]
    return ''.join(out)


# ---------------------------------------------------------------- terminals
LUG, LUG2, HOLE = '#d6d9db', '#b4b8bb', '#3d3f43'


def _tab(x, yb, w, h):
    sw, sh = w * 0.3, h * 0.36
    return (f'<rect x="{n(x - w / 2)}" y="{n(yb - h)}" width="{n(w)}" height="{n(h)}" rx="{n(min(3.0, w * 0.2))}" fill="{LUG}" {THIN}/>'
            f'<rect x="{n(x - sw / 2)}" y="{n(yb - h + h * 0.15)}" width="{n(sw)}" height="{n(sh)}" rx="{n(sw / 2)}" fill="{HOLE}" stroke="none"/>')


def _arm(x, y, length, w, ang, side):
    x0 = 0 if side > 0 else -length
    sl, sw = length * 0.32, w * 0.36
    sx = (length * 0.66 - sl / 2) if side > 0 else (-length * 0.66 - sl / 2)
    return (f'<g transform="translate({n(x)} {n(y)}) rotate({n(-ang * side)})"><rect x="{n(x0)}" y="{n(-w / 2)}" width="{n(length)}" height="{n(w)}" rx="{n(min(3.0, w * 0.35))}" fill="{LUG}" {THIN}/>'
            f'<rect x="{n(sx)}" y="{n(-sw / 2)}" width="{n(sl)}" height="{n(sw)}" rx="{n(sw / 2)}" fill="{HOLE}" stroke="none"/></g>')


def terminal(p):
    """Tag-strip terminal drawn in the 12 o'clock frame (y negative = towards the rim). All parts are mirrored about the axis."""
    s = []
    for d in p.get('leads', []):                     # braided lead-out wires
        s.append(f'<path d="{d}" fill="none" stroke="#b9a98a" stroke-width="2.2"/>')
    if 'poly' in p:                                  # insulating plate given as half-outline [(x, y)...] on the right side
        pts, fill = p['poly']
        full = pts + [(-x, y) for x, y in reversed(pts)]
        s.append(f'<polygon points="{" ".join(f"{n(x)},{n(y)}" for x, y in full)}" fill="{fill}" {THIN}/>')
    if 'board' in p:
        w, yt, yb, fill = p['board'][:4]
        rx = p['board'][4] if len(p['board']) > 4 else 2
        s.append(f'<rect x="{n(-w / 2)}" y="{n(yt)}" width="{n(w)}" height="{n(yb - yt)}" rx="{rx}" fill="{fill}" {THIN}/>')
    if 'bar' in p:                                   # cross bar of a cross-shaped board
        w, yt, yb, fill = p['bar']
        s.append(f'<rect x="{n(-w / 2)}" y="{n(yt)}" width="{n(w)}" height="{n(yb - yt)}" rx="2" fill="{fill}" {THIN}/>')
    for dx, y, r in p.get('eyelets', []):
        for sg in (-1, 1):
            s.append(f'<circle cx="{n(sg * dx)}" cy="{n(y)}" r="{r}" fill="{p.get("eyelet_fill", LUG)}" {THIN}/><circle cx="{n(sg * dx)}" cy="{n(y)}" r="{n(r * 0.42)}" fill="{HOLE}" stroke="none"/>')
    if 'rivet' in p:
        x, y, rx, ry = p['rivet']
        s.append(f'<ellipse cx="{n(x)}" cy="{n(y)}" rx="{rx}" ry="{ry}" fill="{LUG2}" {THIN}/>')
    if 'screw' in p:
        x, y, r = p['screw']
        k = r * 0.55
        s.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{r}" fill="{LUG}" {THIN}/><path d="M{n(x - k)} {n(y)}H{n(x + k)}M{n(x)} {n(y - k)}V{n(y + k)}" fill="none" stroke="#6b6e72" stroke-width="1.4"/>')
    if 'pinhole' in p:
        x, y, r = p['pinhole']
        s.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{r}" fill="#0c0c0d" stroke="none"/>')
    if 'marks' in p:                                 # + on the left, - on the right
        dx, y = p['marks'][:2]
        col = p['marks'][2] if len(p['marks']) > 2 else '#5d5f62'
        s.append(f'<path d="M{n(-dx - 4)} {n(y)}H{n(-dx + 4)}M{n(-dx)} {n(y - 4)}V{n(y + 4)}M{n(dx - 4)} {n(y)}H{n(dx + 4)}" fill="none" stroke="{col}" stroke-width="1.3"/>')
    if 'arm' in p:
        x0, length, w, ang, y = p['arm']
        s += [_arm(sg * x0, y, length, w, ang, sg) for sg in (-1, 1)]
    if 'tab' in p:
        dx, w, h, yb = p['tab']
        s += [_tab(sg * dx, yb, w, h) for sg in (-1, 1)]
    if 'clamp' in p:                                 # folded foot of the tab
        dx, w, yt, yb = p['clamp']
        s += [f'<rect x="{n(sg * dx - w / 2)}" y="{n(yt)}" width="{n(w)}" height="{n(yb - yt)}" rx="2.5" fill="{LUG2}" {THIN}/>' for sg in (-1, 1)]
    if 'solder' in p:
        dx, y, r = p['solder']
        s += [f'<circle cx="{n(sg * dx)}" cy="{n(y)}" r="{r}" fill="#e3e5e6" {THIN}/>' for sg in (-1, 1)]
    for x, y, rx, ry, fill, eight in p.get('dots', []):
        s.append(f'<ellipse cx="{n(x)}" cy="{n(y)}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="none"/>')
        if eight:
            s.append(f'<circle cx="{n(x)}" cy="{n(y - 2.7)}" r="2.3" fill="none" stroke="#12301f" stroke-width="1.5"/><circle cx="{n(x)}" cy="{n(y + 2.9)}" r="2.8" fill="none" stroke="#12301f" stroke-width="1.5"/>')
    return ''.join(s)


# ---------------------------------------------------------------- housing
def flat_circle(R, d, nflat=4, a0=0.0, fillet=3.0):
    """Circle of radius R cut by nflat chords at distance d from the centre (first flat centred on angle a0)."""
    deg = np.arange(0, 360, 0.25)
    per = 360.0 / nflat
    rel = (deg - a0 + per / 2) % per - per / 2
    r = np.minimum(R, d / np.cos(np.radians(rel)))
    k = int(fillet / 0.25)
    if k:
        w = np.hanning(2 * k + 3)[1:-1]
        r = np.convolve(np.concatenate([r[-k:], r, r[:k]]), w / w.sum(), 'valid')
    th = np.radians(deg)
    pts = np.stack([r * np.sin(th), -r * np.cos(th)], 1)
    return 'M' + 'L'.join(f'{n(x)} {n(y)}' for x, y in simplify(pts, 0.12)) + 'Z'


def housing_svg(key, c):
    h = []
    for op in c['h']:
        k = op[0]
        if k == 'outline':       # ('outline', fill[, r])  round frame
            h.append(f'<circle r="{op[2] if len(op) > 2 else RN}" fill="{op[1]}"/>')
        elif k == 'flatrim':     # ('flatrim', fill, R, d[, nflat, a0])  round frame with flats
            h.append(f'<path d="{flat_circle(op[2], op[3], *(op[4:6] if len(op) > 4 else ()))}" fill="{op[1]}"/>')
        elif k == 'ticks':       # ('ticks', n, a0, r0, r1[, cls])  short radial lines (gasket joints)
            cls = op[5] if len(op) > 5 else 'thin soft'
            for i in range(op[1]):
                (x0, y0), (x1, y1) = pol(op[3], op[2] + i * 360 / op[1]), pol(op[4], op[2] + i * 360 / op[1])
                h.append(f'<path d="M{n(x0)} {n(y0)}L{n(x1)} {n(y1)}" fill="none"{A(cls)}/>')
        elif k == 'ears':        # ('ears', n, a0, r, rad, fill)  small lobes drawn under the rim
            for i in range(op[1]):
                x, y = pol(op[3], op[2] + i * 360 / op[1])
                h.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{op[4]}" fill="{op[5]}"/>')
        elif k == 'disc':        # ('disc', r, fill[, cls])
            h.append(f'<circle r="{op[1]}" fill="{op[2]}"{A(op[3] if len(op) > 3 else "")}/>')
        elif k == 'line':        # ('line', r)
            h.append(f'<circle r="{op[1]}" fill="none"{A("thin soft")}/>')
        elif k == 'holes':       # ('holes', n, r, rad, a0, fill)
            _, cnt, r, rad, a0, fill = op[:6]
            for i in range(cnt):
                x, y = pol(r, a0 + i * 360 / cnt)
                h.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{rad}" fill="{fill}" {THIN}/>')
        elif k == 'windows':
            h.append(windows_svg(c, op[1]))
        elif k == 'rect':        # ('rect', angle, r, w, h, fill[, rx, cls])  centred at polar (r, angle), long side tangential
            _, a, r, w_, h_, fill = op[:6]
            rx = op[6] if len(op) > 6 else 2
            h.append(f'<rect transform="rotate({a})" x="{n(-w_ / 2)}" y="{n(-r - h_ / 2)}" width="{w_}" height="{h_}" rx="{rx}" fill="{fill}"{A(op[7] if len(op) > 7 else "thin")}/>')
        elif k == 'dot':         # ('dot', angle, x, y, rad, fill[, cls])  x/y in the 12 o'clock frame, then rotated
            h.append(f'<circle transform="rotate({op[1]})" cx="{op[2]}" cy="{op[3]}" r="{op[4]}" fill="{op[5]}"{A(op[6] if len(op) > 6 else "thin")}/>')
        elif k == 'spokes':      # ('spokes', n, a0, r0, r1, w0, w1, fill)
            _, cnt, a0, r0, r1, w0, w1, fill = op
            for i in range(cnt):
                h.append(f'<path transform="rotate({a0 + i * 360 / cnt})" d="M{-w0 / 2} {-r0}L{w0 / 2} {-r0}L{w1 / 2} {-r1}L{-w1 / 2} {-r1}Z" fill="{fill}"/>')
        elif k == 'term':        # ('term', angle, {parts})
            h.append(f'<g transform="rotate({op[1]})">{terminal(op[2])}</g>')
        elif k == 'raw':
            h.append(op[1])
        else:
            raise ValueError(k)
    return ''.join(h)


def label_svg(key, c):
    import art
    lc = c['label']
    st = state(key)
    r = lc.get('draw_r') or st['lr']
    out = []
    if lc.get('grad'):
        stops = ''.join(f'<stop offset="{o}" stop-color="{col}"/>' for o, col in lc['grad'])
        out.append(f'<defs><linearGradient id="g-{key}" x1="0" y1="0" x2="0" y2="1">{stops}</linearGradient></defs>')
    for i, b in enumerate(lc.get('base', [])):
        stroke = f' stroke="{INK}" stroke-width="1.2"' if i == 0 or (len(b) > 2 and b[2]) else ''
        fill = f'url(#g-{key})' if b[1] == 'grad' else b[1]
        out.append(f'<circle r="{n(b[0] * r)}" fill="{fill}"{stroke}/>')
    p = wp(key + '_layers.json')
    k = r / LR
    if os.path.exists(p) and not lc.get('no_layers'):
        for ly in json.load(open(p)):
            out.append(f'<path transform="scale({k:.5f})" fill="{ly["fill"]}" fill-rule="evenodd" d="{ly["d"]}"/>')
    if key in art.ART:          # recreated artwork, drawn in a frame where the label radius is 1000
        out.append(f'<g transform="scale({r / 1000:.5f})">{art.ART[key]()}</g>')
    if lc.get('special') == 'v30':
        pl = st['pole']
        out.insert(1, f'<circle r="{n(r * 1.0098)}" fill="none" stroke="{lc["gold"]}" stroke-width="{n(r * 0.0195)}"/>')
        out.append(f'<circle r="{n(pl["r_out"] * k)}" fill="{lc["gold"]}"/>')
        out.append(f'<circle r="{n(pl["r_in"] * k)}" fill="#cdd5cc" stroke="{INK}" stroke-width="1.2"/>')
        out.append(f'<circle r="{n(r * 0.06)}" fill="#5f7682" stroke="{INK}" stroke-width="1.2"/>')
    for b in lc.get('pole', []):
        out.append(f'<circle r="{n(b[0] * r)}" fill="{b[1]}" stroke="{INK}" stroke-width="1.2"/>')
    return ''.join(out)


def build(keys, CFG):
    os.makedirs(os.path.join(PROJ, 'graphics'), exist_ok=True)
    os.makedirs(os.path.join(PROJ, '_trace_work', 'work'), exist_ok=True)
    for key in keys:
        c = CFG[key]
        body = f'<g {GATTR}>{housing_svg(key, c)}</g><g>{label_svg(key, c)}</g>'
        title = c['title']
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-500 -500 1000 1000" role="img" aria-label="{title}, rear view">'
               f'<title>{title}, rear view</title>{body}</svg>')
        open(os.path.join(PROJ, 'graphics', c['file'] + '.svg'), 'w', encoding='utf-8').write(svg)
        ref = os.path.join(PROJ, '_trace_work', 'work', key + '_frame.jpg')
        if not os.path.exists(ref) or os.path.getmtime(ref) < os.path.getmtime(wp(key + '_frame.png')):
            magick(wp(key + '_frame.png'), '-gamma', c.get('gamma', 1.0), '-quality', 84, ref)
        ov = f'<g {GATTR}>{housing_svg(key, c)}</g>'
        html = ('<!doctype html><meta charset=utf-8><style>body{margin:0;background:#333}svg{display:block;width:100vmin;height:100vmin}'
                '.o *{fill:none!important;stroke:#ff2bd6!important;stroke-width:1.2!important;stroke-opacity:1!important}</style>'
                f'<svg id="o" viewBox="0 0 1000 1000"><image href="work/{key}_frame.jpg" width="1000" height="1000"/><g class="o" transform="translate(500 500)">{ov}'
                '</g><g transform="translate(500 500)" fill="none" stroke="#ffe600" stroke-width=".7" stroke-opacity=".75">' + ''.join(f'<circle r="{r}"/>' for r in range(50, 500, 50)) + ''.join(f'<path transform="rotate({a})" d="M0 -60V-500"/>' for a in range(0, 360, 15)) + ''.join(f'<text x="3" y="{-r + 11}" font-size="11" fill="#ffe600" stroke="none">{r}</text>' for r in range(100, 500, 50)) + '</g></svg>'
                f'<svg id="r" viewBox="-500 -500 1000 1000" style="background:#f1ede4">{body}</svg>')
        open(os.path.join(PROJ, '_trace_work', f'check_{key}.html'), 'w', encoding='utf-8').write(html)
        # overlay raster for quick checks: housing outlines over the photo
        osvg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="1400" viewBox="-500 -500 1000 1000"><g fill="none" stroke="#ff2bd6" stroke-width="1.3">'
                + housing_svg(key, c).replace('fill="', 'fill="none" data-f="').replace(THIN, '').replace('stroke="none"', '').replace('stroke-opacity=".4"', '') + '</g></svg>')
        open(wp(key + '_ov.svg'), 'w', encoding='utf-8').write(osvg)
        print(f'{key}: {len(svg) / 1024:.0f} KB')


if __name__ == '__main__':
    from cfg import CFG
    build([a for a in sys.argv[1:] if not a.startswith('--')] or list(CFG), CFG)
