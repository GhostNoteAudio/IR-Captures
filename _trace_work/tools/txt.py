"""Text as vector outlines: ImageMagick renders the string large, the result is traced, scaled and (optionally) bent round a circle.
Nothing in the output depends on fonts being installed on the viewer's machine."""
import math, subprocess
import numpy as np
from tracelib import contours, area, simplify, smooth_path

PX = 240          # render size (pointsize) used for tracing
_cache = {}


def _render(s, font, kerning_px=0.0, px=PX):
    bold = 0.0
    if '@' in font:                      # "Font@6": faux bold, stroke of 6 px at the tracing size
        font, b = font.split('@')
        bold = float(b)
    cmd = ['magick', '-background', 'black', '-fill', 'white', '-font', font, '-pointsize', str(px)]
    if bold:
        cmd += ['-stroke', 'white', '-strokewidth', str(bold)]
    if kerning_px:
        cmd += ['-kerning', f'{kerning_px:.2f}']
    cmd += ['label:@-', '-depth', '8', 'pgm:-']
    data = subprocess.run(cmd, input=s.replace('%', '%%').encode('utf-8'), capture_output=True, check=True).stdout
    parts = data.split(None, 4)
    w, h = int(parts[1]), int(parts[2])
    return np.frombuffer(data[len(data) - w * h:], np.uint8).reshape(h, w).astype(np.float32)


def _metrics(font, px=PX):
    """Baseline row and cap height (px) of the font at the tracing size."""
    if font not in _cache:
        g = _render('H', font, px=px)
        rows = np.nonzero(g.max(1) > 128)[0]
        _cache[font] = (int(rows[-1]) + 1, int(rows[-1] - rows[0] + 1), g.shape[0])
    return _cache[font]


def text_loops(s, font, cap, tracking=0.0, px=PX):
    """Outlines of the string with the baseline at y=0 (y negative = up) and x starting at 0. `cap` = cap height in output units;
    tracking = extra letter spacing as a fraction of the cap height. Returns (loops, advance width)."""
    base, caph, canvas = _metrics(font, px)
    k = cap / caph
    g = _render(s, font, tracking * caph, px)
    cols = np.nonzero(g.max(0) > 128)[0]
    x0, x1 = (int(cols[0]), int(cols[-1]) + 1) if len(cols) else (0, 0)
    loops = []
    for lp in contours(g, 127.5):
        if abs(area(lp)) < 3:
            continue
        q = simplify(lp, max(0.45, 0.22 / k))
        if len(q) >= 3:
            loops.append(np.stack([(q[:, 0] - x0) * k, (q[:, 1] - base) * k], 1))
    return loops, (x1 - x0) * k


def _d(loops, nd=1):
    return ''.join(smooth_path(q, corner_deg=38, dmax=6.0, nd=nd) for q in loops)


def text(s, font, cap, x=0.0, y=0.0, anchor='middle', tracking=0.0, rot=0.0, sx=1.0):
    """Path data for a straight line of text; (x, y) is the anchor point on the baseline. sx squeezes/stretches horizontally."""
    loops, w = text_loops(s, font, cap, tracking)
    w *= sx
    ox = {'start': 0.0, 'middle': -w / 2, 'end': -w}[anchor]
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    out = []
    for q in loops:
        px_, py_ = q[:, 0] * sx + ox, q[:, 1]
        out.append(np.stack([x + px_ * ca - py_ * sa, y + px_ * sa + py_ * ca], 1))
    return _d(out)


def arc(s, font, cap, R, at, side='top', tracking=0.0, sx=1.0):
    """Text bent round a circle centred on the origin. `at` = angle (deg clockwise from 12 o'clock) of the middle of the string.
    side='top': baseline on radius R, letter tops point outwards, reads clockwise.
    side='bottom': letter tops point to the centre, reads anticlockwise (upright at 6 o'clock); R is still the baseline radius."""
    loops, w = text_loops(s, font, cap, tracking)
    w *= sx
    out = []
    for q in loops:
        u = q[:, 0] * sx - w / 2
        v = -q[:, 1]                       # height above the baseline
        if side == 'top':
            th = math.radians(at) + u / R
            r = R + v
        else:
            th = math.radians(at) - u / R
            r = R - v
        out.append(np.stack([r * np.sin(th), -r * np.cos(th)], 1))
    return _d(out)


def width(s, font, cap, tracking=0.0):
    return text_loops(s, font, cap, tracking)[1]


def P(d, fill, extra=''):
    return f'<path d="{d}" fill="{fill}"{extra}/>'


def fit(s, font, cap, target):
    """Tracking that makes the string `target` wide."""
    w0 = width(s, font, cap, 0.0)
    w1 = width(s, font, cap, 0.5)
    return 0.5 * (target - w0) / (w1 - w0)
