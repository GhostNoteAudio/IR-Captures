"""Idealised microphone drawings.  python mics.py [keys...]
Each mic is built in the pixel space of its upright reference view (mic/<key>_up.png, 680x800): the outline comes from the measured,
symmetrised silhouette; grilles, slots, seams and screws are generated from measured positions; logos are traced from close-ups."""
import json, math, os, subprocess, sys
import numpy as np
from tracelib import load_rgb, blur, contours, area, simplify, smooth_path, _rdp_open
import txt

HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.join(HERE, 'mic')
PROJ = 'C:/Src/GhostNote/IR Captures'
INK = '#1b1a17'
OUT_H = 940.0          # drawn length of every mic in output units (viewBox is 600 x 1000)


def n(v):
    return f'{v:.1f}'.rstrip('0').rstrip('.')


def otsu(v):
    h, e = np.histogram(v, 96)
    p = h / h.sum()
    w = np.cumsum(p)
    m = np.cumsum(p * (e[:-1] + e[1:]) / 2)
    var = (m[-1] * w - m) ** 2 / (w * (1 - w) + 1e-9)
    return float(e[int(np.argmax(var))])


class Mic:
    def __init__(self, key):
        self.key = key
        p = json.load(open(os.path.join(M, key + '_prof.json')))
        self.y0, self.y1, self.cx = p['y0'], p['y1'], round(p['cx'] * 2) / 2
        hw = np.array(p['hw'])
        k = np.array([1, 2, 3, 2, 1]) / 9.0
        self.hw = np.convolve(np.pad(hw, 2, mode='edge'), k, 'valid')
        self.k = OUT_H / (self.y1 - self.y0)
        self.sw = 2.4 / self.k          # outline width in reference px
        self.thin = 1.3 / self.k
        self.defs, self.body = [], []

    # ---- geometry from the silhouette
    def h(self, y):
        return np.interp(y, np.arange(self.y0, self.y1 + 1), self.hw)

    def side(self, ya, yb, eps=0.7, dh=0.0):
        ys = np.arange(ya, yb + 1e-6, 1.0)
        if ys[-1] < yb:
            ys = np.append(ys, yb)
        return _rdp_open(np.stack([self.h(ys) + dh, ys], 1), eps)

    def poly(self, ya, yb, eps=0.7, a=-1.0, b=1.0, dh=0.0):
        """Polygon between the fractions a and b of the half-width (a=-1, b=1 is the full outline)."""
        s = self.side(ya, yb, eps, dh)
        left = np.stack([self.cx + a * s[:, 0], s[:, 1]], 1)
        right = np.stack([self.cx + b * s[:, 0], s[:, 1]], 1)[::-1]
        return np.vstack([left, right])

    def path(self, ya, yb, eps=0.7, rnd=7.0, **kw):
        return smooth_path(self.poly(ya, yb, eps, **kw), corner_deg=38, dmax=rnd, nd=1)

    # ---- drawing
    def add(self, s):
        self.body.append(s)

    def section(self, ya, yb, fill, hl=None, sh=None, eps=0.7, rnd=7.0, stroke=True):
        """A length of the body between ya and yb. hl / sh = colour of a highlight strip (left of centre) / shade strip (right edge)."""
        d = self.path(ya, yb, eps, rnd)
        self.add(f'<path d="{d}" fill="{fill}" stroke="none"/>')
        if sh:
            self.add(f'<path d="{self.path(ya, yb, eps, rnd, a=0.66, b=1.0)}" fill="{sh}" stroke="none"/>')
        if hl:
            self.add(f'<path d="{smooth_path(self.poly(ya + 1, yb - 1, eps, a=-0.58, b=-0.3), 38, 3, 1)}" fill="{hl}" stroke="none"/>')
        if stroke:
            self.add(f'<path d="{d}" fill="none"/>')
        return d

    def seam(self, y, cls='thin', dh=0.0, col=None):
        hw = float(self.h(y)) + dh
        c = f' stroke="{col}"' if col else ''
        self.add(f'<path d="M{n(self.cx - hw)} {n(y)}H{n(self.cx + hw)}" fill="none" stroke-width="{n(self.thin if cls == "thin" else self.sw)}"{c}/>')

    def screw(self, x, y, r=4.5, fill='#b9bbbd', slot='cross'):
        k = r * 0.62
        s = f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{fill}" stroke-width="{n(self.thin)}"/>'
        if slot == 'cross':
            s += f'<path d="M{n(x - k)} {n(y)}H{n(x + k)}M{n(x)} {n(y - k)}V{n(y + k)}" fill="none" stroke-width="{n(self.thin * 0.8)}"/>'
        elif slot == 'line':
            s += f'<path d="M{n(x - k)} {n(y + k * 0.5)}L{n(x + k)} {n(y - k * 0.5)}" fill="none" stroke-width="{n(self.thin * 0.9)}"/>'
        elif slot == 'hex':
            s += f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r * 0.45)}" fill="#111" stroke="none"/>'
        self.add(s)

    def pattern(self, pid, w, h, content, bg=None, rot=0):
        t = f' patternTransform="rotate({rot} {n(self.cx)} 0)"' if rot else ''
        b = f'<rect width="{n(w)}" height="{n(h)}" fill="{bg}"/>' if bg else ''
        self.defs.append(f'<pattern id="{self.key}-{pid}" width="{n(w)}" height="{n(h)}" x="{n(self.cx)}" patternUnits="userSpaceOnUse"{t}>{b}{content}</pattern>')
        return f'url(#{self.key}-{pid})'

    def weave(self, pid, pitch, wire, bg, col, diag=False):
        """Woven wire mesh: two sets of parallel wires. diag=True turns it 45 degrees."""
        p = pitch
        c = (f'<path d="M0 {n(p / 2)}H{n(p)}M{n(p / 2)} 0V{n(p)}" fill="none" stroke="{col}" stroke-width="{n(wire)}"/>')
        return self.pattern(pid, p, p, c, bg, 45 if diag else 0)

    def hexmesh(self, pid, flat, wire, col, bg=None):
        """Honeycomb lattice (pointy-top hexagons, `flat` across flats)."""
        a = flat / math.sqrt(3)
        w, h = flat, 3 * a
        d = ''
        for cx_, cy_ in ((0, 0), (w, 0), (w / 2, 1.5 * a), (0, 3 * a), (w, 3 * a)):
            pts = [(cx_ + a * math.sin(math.radians(60 * i)), cy_ - a * math.cos(math.radians(60 * i))) for i in range(6)]
            d += 'M' + 'L'.join(f'{n(x)} {n(y)}' for x, y in pts) + 'Z'
        return self.pattern(pid, w, h, f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{n(wire)}"/>', bg)

    def clip(self, cid, d):
        self.defs.append(f'<clipPath id="{self.key}-{cid}"><path d="{d}"/></clipPath>')
        return f'clip-path="url(#{self.key}-{cid})"'

    def text(self, s, font, cap, x, y, fill, anchor='middle', tracking=0.0, sx=1.0, rot=0.0, extra=''):
        self.add(f'<path d="{txt.text(s, font, cap, x, y, anchor, tracking, rot, sx)}" fill="{fill}" stroke="none"{extra}/>')

    def logo(self, box, m, u0, fill, rot=False, light=True, thr=None, min_area=10.0, extra='', eps=0.6, white=False, local=None):
        """Trace artwork from the close-up capture (mic/<key>_logo.jpg). box is in close-up px; m and u0 say how the close-up maps to
        the upright view (magnification, and the upright point shown at the centre of the close-up)."""
        rgb = load_rgb(os.path.join(M, self.key + '_logo.jpg'))
        lum = blur(rgb.min(2) if white else rgb.mean(2), 0.9)       # white=True: only near-white counts (ignores coloured or glossy areas)
        x0, y0, x1, y1 = box
        f = np.full(lum.shape, -1e3, np.float32)
        if local is not None:               # brighter (or darker) than the surroundings by `local`: ignores gloss and shading
            d = (lum - blur(lum, 22.0)) * (1 if light else -1) - local
            f[y0:y1, x0:x1] = d[y0:y1, x0:x1]
        else:
            t = thr if thr is not None else otsu(lum[y0:y1, x0:x1])
            f[y0:y1, x0:x1] = (lum[y0:y1, x0:x1] - t) * (1 if light else -1)
        ds = []
        for lp in contours(f, 0.0):
            if abs(area(lp)) < min_area:
                continue
            q = simplify(lp, eps)
            if len(q) < 3:
                continue
            if rot:
                up = np.stack([u0[0] - (q[:, 1] - 340) / m, u0[1] + (q[:, 0] - 400) / m], 1)
            else:
                up = np.stack([u0[0] + (q[:, 0] - 400) / m, u0[1] + (q[:, 1] - 340) / m], 1)
            ds.append(smooth_path(up, 50.0, 5.0 / m, 2))
        self.add(f'<path d="{"".join(ds)}" fill="{fill}" fill-rule="evenodd" stroke="none"{extra}/>')

    # ---- output
    def svg(self, title):
        k = self.k
        tx, ty = -self.cx * k, -(self.y0 + self.y1) / 2 * k
        g = (f'<g transform="translate({tx:.2f} {ty:.2f}) scale({k:.5f})" stroke="{INK}" stroke-width="{n(self.sw)}" stroke-linejoin="round" stroke-linecap="round">'
             + ''.join(self.body) + '</g>')
        defs = f'<defs>{"".join(self.defs)}</defs>' if self.defs else ''
        full = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-300 -500 600 1000" role="img" aria-label="{title}"><title>{title}</title>{defs}{g}</svg>')
        dbg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="680" height="800" viewBox="0 0 680 800">{defs}<g stroke="{INK}" stroke-width="{n(self.sw)}" stroke-linejoin="round" stroke-linecap="round">'
               + ''.join(self.body) + '</g></svg>')
        return full, dbg


# ====================================================================== the seven microphones
def sm57():
    m = Mic('sm57')
    cx = m.cx
    BODY, HL, SH = '#4b4c4f', '#5d5e61', '#3c3d40'
    mesh = m.weave('mesh', 5.0, 1.5, '#55575a', '#d9dbdc')
    m.section(m.y0, 21, mesh, rnd=5)
    cap = m.section(21, 96, '#161617', rnd=4)
    R = float(m.h(60))
    g = [f'<g {m.clip("cap", cap)} stroke="none">']
    for th in range(-70, 71, 20):                                   # openings between the fins
        x, w = cx + R * math.sin(math.radians(th)), 10.5 * math.cos(math.radians(th))
        g.append(f'<rect x="{n(x - w / 2)}" y="27" width="{n(w)}" height="64" rx="{n(w * 0.3)}" fill="#050506"/>')
    for th in range(-80, 81, 20):                                   # light catching the fins
        x = cx + R * math.sin(math.radians(th))
        g.append(f'<rect x="{n(x - 0.8)}" y="26" width="1.6" height="66" fill="#6e6f72"/>')
    m.add(''.join(g) + '</g>')
    m.section(96, 110, '#222224', rnd=3)
    band = m.section(110, 138, '#1b1b1c', rnd=3)
    cb = ' ' + m.clip('band', band)                               # band lettering reset in type; the neighbours wrap out of view
    W = '#f3f3f1'
    m.text('SM57', 'Lato-Heavy', 12.0, cx, 130.0, W, tracking=txt.fit('SM57', 'Lato-Heavy', 12.0, 44.0))
    m.text('SHURE', 'Arial-Bold-Italic', 12.0, cx - 62.5, 130.0, W, anchor='end', sx=0.72, extra=cb)
    m.text('DYNAMIC', 'Lato-Heavy', 12.0, cx + 58.5, 130.0, W, anchor='start', sx=0.72, extra=cb)
    m.section(138, 144, '#131314', rnd=2)
    m.section(144, 158, '#2a2a2c', rnd=2)
    for y in (148, 151, 154):
        m.seam(y, col='#57585b')
    m.section(158, 321, BODY, HL, SH, rnd=6)
    m.section(321, m.y1, BODY, HL, SH, rnd=9)
    return m, 'mic-shure-sm57', 'Shure SM57'


def sm58():
    m = Mic('sm58')
    cx = m.cx
    BODY, HL, SH = '#3c3d40', '#4f5053', '#2f3033'
    mesh = m.weave('mesh', 12.5, 3.3, '#2f3032', '#d4d7d9', diag=True)
    m.section(m.y0, 114, mesh, rnd=10, eps=0.5)
    m.section(136, 205, mesh, rnd=8, eps=0.5)
    m.section(113, 137, '#c3c6c9', '#e6e8e9', '#a3a6aa', rnd=5)
    m.section(205, 228, '#bfc2c5', '#e0e2e3', '#9c9fa3', rnd=4)
    band = m.section(228, 256, '#1c1c1d', rnd=3)
    m.logo((236, 288, 592, 382), 4.0, (340, 243), '#eceded', thr=140)
    for x in (275.0, 411.0):
        m.text('SM58', 'Arial', 10.5, x, 251.7, '#cfd0d1', sx=0.86, extra=' ' + m.clip('band', band))
    m.section(256, 333, BODY, HL, SH, rnd=5)
    m.section(333, m.y1, BODY, HL, SH, rnd=9)
    m.screw(cx + 2, 707, 5.0, '#77797c', 'line')
    m.add(f'<rect x="{n(cx - 8)}" y="772" width="16" height="9" rx="4.5" fill="#0c0c0d" stroke="none"/>')
    return m, 'mic-shure-sm58', 'Shure SM58'


def at2020():
    m = Mic('at2020')
    cx = m.cx
    BLK, HL, SH = '#202022', '#3d3e41', '#161617'
    mesh = m.weave('mesh', 9.0, 2.4, '#0b0b0c', '#4b4d51')
    m.section(m.y0, 52, mesh, rnd=10, eps=0.5)
    m.section(50, 376, BLK, None, None, rnd=10)
    w = 107.0
    win = (f'M{n(cx - w)} 110Q{n(cx - w)} 96 {n(cx - w + 14)} 96H{n(cx + w - 14)}Q{n(cx + w)} 96 {n(cx + w)} 110V350'
           f'Q{n(cx)} 394 {n(cx - w)} 350Z')
    m.add(f'<path d="{win}" fill="{mesh}" stroke-width="{n(m.thin)}"/>')
    m.add(f'<rect x="{n(cx - 96)}" y="62" width="192" height="12" rx="6" fill="{HL}" stroke="none"/>')
    for a, b in ((-0.975, -0.9), (0.9, 0.975)):
        m.add(f'<path d="{smooth_path(m.poly(100, 345, 0.7, a=a, b=b), 38, 3, 1)}" fill="{HL}" stroke="none"/>')
    m.section(376, 419, '#262628', HL, SH, rnd=3)
    m.logo((112, 316, 690, 432), 4.4, (340, 397), '#f1f1ef', local=28, min_area=30)
    m.section(419, 446, '#1b1b1d', HL, SH, rnd=3)
    m.section(446, 668, BLK, HL, SH, rnd=9)
    m.section(668, 690, '#0f0f10', rnd=2)
    for y in (673, 678, 683):
        m.seam(y, col='#3c3d40')
    m.section(690, m.y1, '#1b1b1d', '#343538', None, rnd=6)
    m.screw(cx, 708, 5.5, '#4a4b4e', 'line')
    return m, 'mic-audio-technica-at2020', 'Audio-Technica AT2020'


def e609():
    m = Mic('e609')
    cx = m.cx
    FR, GREY, HL, SH = '#4c4e51', '#74767a', '#8b8d91', '#606266'
    mesh = m.weave('mesh', 9.2, 2.9, '#4a4c50', '#e4e6e7')
    m.section(456, m.y1, GREY, HL, SH, rnd=8)
    m.section(404, 458, '#63656a', None, SH, rnd=6)
    m.section(m.y0, 406, FR, rnd=26, eps=0.5)
    P = m.poly(m.y0, 404, 0.5)                                   # grille: the frame outline pulled in by the width of the bezel
    yc = (m.y0 + 404) / 2
    q = np.stack([cx + (P[:, 0] - cx) * (1 - 9.5 / 158), yc + (P[:, 1] - yc) * (1 - 9.5 / 197)], 1)
    m.add(f'<path d="{smooth_path(q, 38, 22, 1)}" fill="{mesh}" stroke-width="{n(m.thin)}"/>')
    m.add(f'<rect x="{n(cx - 74)}" y="408" width="148" height="38" fill="none" stroke="#d9dadb" stroke-width="{n(m.thin)}"/>')
    m.text('FRONT', 'Arial', 19.5, cx, 436.5, '#e9eaea', tracking=txt.fit('FRONT', 'Arial', 19.5, 94))
    return m, 'mic-sennheiser-e609', 'Sennheiser e 609 Silver'


def e906():
    """Sennheiser e 906, the side with the round "e" painted on the grille, the name plate and the presence switch.
    Same shell as the e 609 (same published dimensions, same silhouette in the product photos), so it uses that outline."""
    m = Mic('e906')
    cx = m.cx
    FR, BODY, HL, SH = '#1b1c1f', '#2a2b2f', '#44464b', '#1a1b1e'
    WHITE = '#f3f4f5'
    mesh = m.weave('mesh', 9.2, 2.6, '#0f1013', '#7d8695')
    wmesh = m.weave('wmesh', 9.2, 3.3, '#1d1e22', WHITE)           # the same weave with the wires painted white
    m.section(456, m.y1, BODY, HL, SH, rnd=8)
    m.section(404, 458, '#232427', None, SH, rnd=6)
    m.section(m.y0, 406, FR, rnd=26, eps=0.5)
    P = m.poly(m.y0, 404, 0.5)                                   # grille: the frame outline pulled in by the width of the bezel
    yc = (m.y0 + 404) / 2
    q = np.stack([cx + (P[:, 0] - cx) * (1 - 9.5 / 158), yc + (P[:, 1] - yc) * (1 - 9.5 / 197)], 1)
    m.add(f'<path d="{smooth_path(q, 38, 22, 1)}" fill="{mesh}" stroke-width="{n(m.thin)}"/>')

    # round "e": a white disc with the letter left dark, set right of centre (sizes measured on the product photo, mic/e906_grille.jpg)
    R, ly = 95.0, 212.4
    loops, _ = txt.text_loops('e', 'Arial-Bold', 100)
    pts = np.vstack(loops)
    (ex0, ey0), (ex1, ey1) = pts.min(0), pts.max(0)
    k = 104.2 / (ey1 - ey0)                                      # letter height
    tx, ty = cx - 12.3 + (94.8 - (ex1 - ex0) * k) / 2 - ex0 * k, ly - 45.6 - ey0 * k
    d = f'M{n(cx - R)} {n(ly)}a{n(R)} {n(R)} 0 1 0 {n(2 * R)} 0a{n(R)} {n(R)} 0 1 0 {n(-2 * R)} 0Z'
    for lp in loops:
        d += 'M' + 'L'.join(f'{n(x * k + tx)} {n(y * k + ty)}' for x, y in lp) + 'Z'
    m.add(f'<path d="{d}" fill="{wmesh}" fill-rule="evenodd" stroke="none"/>')

    # name plate: traced from the close-up (mic/e906_logo.jpg)
    m.logo((165, 72, 648, 148), 2.764, (cx - 1.8, 509.4), WHITE, white=True, thr=150, min_area=6, eps=0.45)

    # presence switch: slot, knob, and the three response marks beside it
    sy = 505.6
    m.add(f'<rect x="{n(cx - 6.9)}" y="{n(sy - 26)}" width="13.8" height="52" rx="6.9" fill="#0b0c0e" stroke="#4a4c50" stroke-width="{n(m.thin)}"/>')
    m.add(f'<rect x="{n(cx - 4.9)}" y="{n(sy - 5.8)}" width="9.8" height="11.6" rx="1" fill="#e9eaeb" stroke="none"/>')
    marks = (f'M{n(cx - 27.5)} {n(sy - 11.6)}H{n(cx - 16.6)}L{n(cx - 8.9)} {n(sy - 17.4)}M{n(cx - 27.5)} {n(sy)}H{n(cx - 9.2)}'
             f'M{n(cx - 27.5)} {n(sy + 11.6)}H{n(cx - 16.6)}L{n(cx - 8.9)} {n(sy + 17.8)}')
    m.add(f'<path d="{marks}" fill="none" stroke="#dfe0e1" stroke-width="{n(m.thin)}"/>')
    return m, 'mic-sennheiser-e906', 'Sennheiser e 906'


def lct440():
    m = Mic('lct440')
    cx = m.cx
    BLK, PANEL = '#18181a', '#38393c'
    m.section(644, m.y1, '#1a1a1c', '#303134', None, rnd=7)
    m.screw(cx, 693, 5.5, '#2c2d30', 'hex')
    head = m.section(m.y0, 396, BLK, rnd=9, stroke=False)
    hexes = m.hexmesh('hex', 10.4, 2.3, '#55575b')
    gx0, gx1, gy0, gy1 = cx - 138, cx + 138, 41, 396
    m.add(f'<g stroke="none"><rect x="{n(gx0)}" y="{gy0}" width="{n(gx1 - gx0)}" height="{gy1 - gy0}" fill="#0a0a0b"/>'
          f'<circle cx="{n(cx)}" cy="215" r="100" fill="#8dbd39"/><circle cx="{n(cx)}" cy="215" r="87" fill="#a8834f"/>'
          f'<circle cx="{n(cx)}" cy="215" r="5" fill="#e6dfc8"/>'
          f'<rect x="{n(gx0)}" y="{gy0}" width="{n(gx1 - gx0)}" height="{gy1 - gy0}" fill="{hexes}"/></g>')
    m.add(f'<path d="M{n(gx0)} {gy1}V{gy0}H{n(gx1)}V{gy1}" fill="none" stroke-width="{n(m.thin)}"/>')
    m.add(f'<path d="{head}" fill="none"/>')
    m.section(396, 646, BLK, rnd=8)
    m.add(f'<path d="M{n(cx - 114)} 398H{n(cx + 114)}L{n(cx + 99)} 642H{n(cx - 99)}Z" fill="{PANEL}" stroke-width="{n(m.thin)}"/>')
    INKD = '#131314'
    m.logo((168, 52, 624, 120), 2.75, (340, 505), INKD, light=False, thr=52)
    m.logo((236, 178, 562, 498), 2.75, (340, 505), INKD, light=False, thr=52, min_area=60)
    m.logo((208, 558, 598, 630), 2.75, (340, 505), INKD, light=False, thr=45)
    return m, 'mic-lewitt-lct440-pure', 'Lewitt LCT 440 PURE'


def szr2():
    m = Mic('szr2')
    cx = m.cx
    NI, HL, SH, INKG = '#cfc9bd', '#e6e1d8', '#b7b1a4', '#8f8a7f'
    m.section(454, m.y1, NI, HL, SH, rnd=6)
    m.section(337, 456, NI, HL, SH, rnd=3)
    m.seam(364, col='#8f897c')
    m.section(66, 338, '#d6d1c6', rnd=14)                         # side plates
    R = 64.0
    cyl = f'M{n(cx - R)} 66H{n(cx + R)}V338H{n(cx - R)}Z'
    m.add(f'<path d="{cyl}" fill="{NI}" stroke-width="{n(m.thin)}"/>')
    g = [f'<g {m.clip("cyl", cyl)} stroke="none" fill="#2f2a23">']
    for i in range(7):                                            # seven columns of slots, alternate columns offset by half a period
        th = math.radians((i - 3) * 13.5)
        x, w = cx + R * math.sin(th), 7.2 * math.cos(th)
        y = 80.0 - (28.0 if i % 2 else 0.0)
        while y < 338:
            g.append(f'<rect x="{n(x - w / 2)}" y="{n(y)}" width="{n(w)}" height="46" rx="{n(w / 2)}"/>')
            y += 56.0
    m.add(''.join(g) + '</g>')
    m.section(m.y0, 67, NI, HL, SH, rnd=9)
    m.screw(cx, 67, 4.5, '#bdb7aa')
    m.logo((196, 140, 604, 540), 6.5, (339, 421), INKG, light=False)
    m.text('SZ-R2', 'Agency-FB-Bold', 25, cx, 697, INKG, tracking=0.02)
    m.screw(cx, 741, 4.5, '#bdb7aa')
    return m, 'mic-subzero-sz-r2', 'SubZero SZ-R2'


def szr1():
    m = Mic('szr1')
    cx = m.cx
    NAVY, NI = '#272b47', '#d8d1ba'
    m.section(446, m.y1, NAVY, '#363b5c', '#1f2239', rnd=8)
    for x in (cx - 53, cx + 53):
        for y in (486, 735):
            m.screw(x, y, 4.0, '#c9c9c4')
    cone = f'M{n(cx - 22)} 376L{n(cx - 60)} 438V448H{n(cx + 60)}V438L{n(cx + 22)} 376Z'
    m.add(f'<path d="{cone}" fill="#cdc296"/>')
    m.add(f'<path d="M{n(cx - 9)} 376L{n(cx - 28)} 438V447H{n(cx - 12)}V438L{n(cx - 3)} 376Z" fill="#f1e9c6" stroke="none"/>')
    m.add(f'<path d="M{n(cx - 60)} 438H{n(cx + 60)}" fill="none" stroke-width="{n(m.thin)}"/>')
    mesh = m.weave('mesh', 10.5, 2.9, '#575242', '#e3dcc6', diag=True)
    cy, R = 203.0, 191.0
    m.add(f'<circle cx="{n(cx)}" cy="{cy}" r="{R}" fill="{NI}"/>')
    m.add(f'<circle cx="{n(cx)}" cy="{cy}" r="{R - 12}" fill="{mesh}" stroke-width="{n(m.thin)}"/>')
    m.screw(cx, cy - R + 6.5, 3.6, '#c4bda6')
    CREAM = '#dcd9c8'
    m.logo((36, 266, 502, 402), 3.4, (347, 628), CREAM, rot=True, thr=120)
    m.logo((566, 300, 756, 370), 3.4, (347, 628), CREAM, rot=True, thr=120)
    return m, 'mic-subzero-sz-r1', 'SubZero SZ-R1'


MICS = dict(sm57=sm57, sm58=sm58, at2020=at2020, e906=e906, e609=e609, lct440=lct440, szr1=szr1, szr2=szr2)
ORDER = ['sm57', 'sm58', 'e906', 'at2020', 'lct440', 'szr1', 'szr2']      # e609 is kept but no longer built: the captures use the e 906
META = {}


def build(keys):
    os.makedirs(os.path.join(M, 'out'), exist_ok=True)
    for key in keys:
        m, fname, title = MICS[key]()
        full, dbg = m.svg(title)
        open(os.path.join(PROJ, 'graphics', fname + '.svg'), 'w', encoding='utf-8').write(full)
        dp = os.path.join(M, 'out', key + '_dbg.svg')
        open(dp, 'w', encoding='utf-8').write(dbg)
        subprocess.run(['magick', '-background', '#f1ede4', dp, '-flatten', os.path.join(M, 'out', key + '_dbg.png')], check=True)
        subprocess.run(['magick', os.path.join(M, key + '_up.png'), os.path.join(M, 'out', key + '_dbg.png'), '+append', '-quality', '90', os.path.join(M, 'out', key + '_cmp.jpg')], check=True)
        print(f'{key}: {fname}.svg {len(full) / 1024:.0f} KB')


if __name__ == '__main__':
    build([a for a in sys.argv[1:] if not a.startswith('--')] or ORDER)
