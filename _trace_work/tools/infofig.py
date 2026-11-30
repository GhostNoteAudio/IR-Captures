"""Inline SVG figures for the information page. Colours come from the page's CSS tokens (var(--...))."""
import cmath, math

# ---- speaker impedance model, as tools/apply_impedance_correction.py ----
RESISTANCE, RESONANCE, PEAK, Q, CROSSOVER, SLOPE, HF, SOURCE = 6.1, 83.0, 80.0, 3.1, 6600.0, 4.7, 43.0, 8.0


class Circuit:
    def __init__(self):
        self.rise = max(0.0, HF - RESISTANCE)
        self.order = SLOPE / 6.0206
        w0 = 2.0 * math.pi * RESONANCE
        r0 = self.rise_at(RESONANCE)
        self.rp = max(0.1, math.sqrt(max(0.0, PEAK * PEAK - r0.imag * r0.imag)) - RESISTANCE - r0.real)
        self.l = self.rp / (w0 * Q)
        self.c = Q / (w0 * self.rp)

    def rise_at(self, f):
        s = cmath.rect((f / CROSSOVER) ** self.order, self.order * math.pi / 2.0)
        return self.rise * s / (1.0 + s)

    def z(self, f):
        w = 2.0 * math.pi * max(f, 1e-3)
        tank = 1.0 / (1.0 / self.rp + 1.0 / (1j * w * self.l) + 1j * w * self.c)
        return RESISTANCE + tank + self.rise_at(f)

    def gain_db(self, f):
        z = self.z(f)
        return 20 * math.log10(abs(z / (z + SOURCE) * ((RESISTANCE + SOURCE) / RESISTANCE)))


def _curve(fn, d1, yticks, ylab, marks, aria, ref=None):
    """A curve over 20 Hz to 20 kHz (log) from 0 to d1. marks = (frequency, text, anchor, dx, dy); ref = (value, label) dashed line."""
    W, H, L, R, T, B = 720, 300, 52, 16, 18, 40
    f0, f1 = 20.0, 20000.0
    X = lambda fr: L + (W - L - R) * math.log(fr / f0) / math.log(f1 / f0)
    Y = lambda d: T + (H - T - B) * (1 - d / d1)
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{aria}" class="fig">']
    for d in yticks:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(d):.1f}" y2="{Y(d):.1f}" stroke="var(--line)" stroke-width="1" fill="none"/>')
        o.append(f'<text x="{L - 8}" y="{Y(d) + 4:.1f}" text-anchor="end" fill="var(--muted)" font-size="12">{ylab(d)}</text>')
    for fr, t in ((20, '20'), (50, '50'), (100, '100'), (200, '200'), (500, '500'), (1000, '1k'), (2000, '2k'), (5000, '5k'), (10000, '10k'), (20000, '20k')):
        o.append(f'<line x1="{X(fr):.1f}" x2="{X(fr):.1f}" y1="{T}" y2="{H - B}" stroke="var(--line)" stroke-width="1" fill="none"/>')
        o.append(f'<text x="{X(fr):.1f}" y="{H - B + 17}" text-anchor="middle" fill="var(--muted)" font-size="12">{t}</text>')
    o.append(f'<text x="{W - R}" y="{H - 4}" text-anchor="end" fill="var(--muted)" font-size="12">Hz</text>')
    n = 360
    fs = [f0 * (f1 / f0) ** (i / (n - 1)) for i in range(n)]
    d = 'M' + ' L'.join(f'{X(fr):.1f},{Y(fn(fr)):.1f}' for fr in fs)
    o.append(f'<path d="{d} L{W - R},{Y(0):.1f} L{L},{Y(0):.1f} Z" fill="var(--accent)" fill-opacity="0.12" stroke="none"/>')
    if ref:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(ref[0]):.1f}" y2="{Y(ref[0]):.1f}" stroke="var(--muted)" stroke-width="1.2" stroke-dasharray="5 4" fill="none"/>')
        o.append(f'<text x="{W - R - 6}" y="{Y(ref[0]) + 13:.1f}" text-anchor="end" fill="var(--muted)" font-size="12">{ref[1]}</text>')
    o.append(f'<path d="{d}" fill="none" stroke="var(--accent)" stroke-width="2.5" stroke-linejoin="round"/>')
    for fr, txt, anchor, dx, dy in marks:
        o.append(f'<circle cx="{X(fr):.1f}" cy="{Y(fn(fr)):.1f}" r="4" fill="var(--accent)" stroke="var(--surface)" stroke-width="1.5"/>')
        o.append(f'<text x="{X(fr) + dx:.1f}" y="{Y(fn(fr)) + dy:.1f}" text-anchor="{anchor}" fill="var(--fg)" font-size="13" font-weight="600">{txt}</text>')
    o.append('</svg>')
    return ''.join(o)


def impedance_charts():
    """(the speaker's impedance curve, the level the correction adds), both from the model above."""
    c = Circuit()
    fs = [20.0 * 1000 ** (i / 599) for i in range(600)]
    zmag = lambda fr: abs(c.z(fr))
    zlo = min((fr for fr in fs if fr > RESONANCE), key=zmag)
    zchart = _curve(zmag, 90.0, (0, 20, 40, 60, 80), lambda d: f'{d} Ω',
                    [(RESONANCE, f'{zmag(RESONANCE):.0f} Ω at {RESONANCE:.0f} Hz', 'start', 14, 4),
                     (zlo, f'{zmag(zlo):.1f} Ω near {round(zlo, -1):.0f} Hz', 'middle', 0, -14),
                     (20000.0, f'{zmag(20000.0):.0f} Ω at 20 kHz', 'end', -6, -12)],
                    'Impedance of the modelled speaker, 20 Hz to 20 kHz', ref=(RESISTANCE, f'voice coil, {RESISTANCE} Ω'))
    glo = min(fs, key=c.gain_db)
    gchart = _curve(c.gain_db, 8.0, (0, 2, 4, 6, 8), lambda d: f'{"+" if d else ""}{d} dB',
                    [(RESONANCE, f'+{c.gain_db(RESONANCE):.1f} dB at {RESONANCE:.0f} Hz', 'start', 14, -6),
                     (glo, f'+{c.gain_db(glo):.1f} dB near {round(glo, -1):.0f} Hz', 'middle', 0, 24),
                     (20000.0, f'+{c.gain_db(20000.0):.1f} dB at 20 kHz', 'end', -4, 26)],
                    'Level added by the impedance correction, 20 Hz to 20 kHz')
    return zchart, gchart


def position_diagram():
    """Three small drawings in a row that wraps on a narrow screen: the front view with the five positions,
    then one view from above for the on-axis microphone and one for the microphone turned 45 degrees."""
    INK = 'stroke="var(--fig-ink)" stroke-width="1.5"'

    # ---- front view: the five positions along one radius; every label and leader sits above that radius
    o = ['<svg class="f-front" viewBox="0 0 470 300" role="img" aria-label="Front of the speaker with the five microphone positions">']
    cx, cy = 150, 152
    for r, fill in ((132, 'var(--fig-frame)'), (120, 'var(--fig-surround)'), (106, 'var(--fig-cone)'), (34, 'var(--fig-cap)')):
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" {INK}/>')
    pos = [('Centre', 0), ('CentreOffset', 17), ('CapEdge', 34), ('ConeMid', 70), ('ConeEdge', 104)]
    o.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + 104}" y2="{cy}" stroke="var(--accent)" stroke-width="1.5" stroke-dasharray="3 3" fill="none"/>')
    lx = 322
    for i, (name, r) in enumerate(pos):
        x, ly = cx + r, 34 + i * 24                    # the outermost point takes the lowest label, so no leader crosses another
        o.append(f'<path d="M{x},{cy} L{x},{ly} L{lx - 8},{ly}" fill="none" stroke="var(--muted)" stroke-width="1"/>')
        o.append(f'<text x="{lx}" y="{ly + 4}" fill="var(--fg)" font-size="13" font-family="var(--mono)">{name}</text>')
    for name, r in pos:
        o.append(f'<circle cx="{cx + r}" cy="{cy}" r="5" fill="var(--accent)" stroke="var(--surface)" stroke-width="1.5"/>')
    o.append('</svg>')
    front = ''.join(o)

    # ---- views from above
    scale = 14.0                                        # px per cm
    k = math.sqrt(0.5)

    def above(label, aim, ux, uy, ang, marks, side):
        """aim = where the mic points, as an x offset from the middle of the speaker; (ux, uy) = unit vector from that point back to the mic."""
        o = [f'<svg class="f-top" viewBox="0 0 230 250" role="img" aria-label="{label}, seen from above">']
        bx, by, half, cap, depth = 115, 62, 85, 26, 40
        o.append(f'<path d="M{bx - half},{by} L{bx - cap},{by - depth} L{bx + cap},{by - depth} L{bx + half},{by}" fill="var(--fig-cone)" {INK} stroke-linejoin="round"/>')
        o.append(f'<path d="M{bx - cap},{by - depth} Q{bx},{by - depth + 14} {bx + cap},{by - depth}" fill="var(--fig-cap)" {INK}/>')
        o.append(f'<line x1="{bx - 105}" y1="{by}" x2="{bx + 105}" y2="{by}" stroke="var(--fig-ink)" stroke-width="2.5" fill="none"/>')
        o.append(f'<text x="{bx + 105}" y="{by + 15}" text-anchor="end" fill="var(--muted)" font-size="11">baffle</text>')
        tx, ty = bx + aim, by
        d0, d1 = min(m for m, _ in marks), max(m for m, _ in marks)
        o.append(f'<line x1="{tx + ux * d0 * scale:.1f}" y1="{ty + uy * d0 * scale:.1f}" x2="{tx + ux * d1 * scale:.1f}" y2="{ty + uy * d1 * scale:.1f}" '
                 f'stroke="var(--accent)" stroke-width="1.5" stroke-dasharray="3 3" fill="none"/>')
        px, py = -uy * side, ux * side                 # the side of the line the ticks and labels go
        for dcm, lab in marks:
            x, y = tx + ux * dcm * scale, ty + uy * dcm * scale
            o.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x + px * 8:.1f}" y2="{y + py * 8:.1f}" stroke="var(--accent)" stroke-width="1.5" fill="none"/>')
            if lab:
                anchor = 'end' if px < -0.3 else 'start' if px > 0.3 else 'middle'
                dy = 15 if (dcm == 0 and abs(py) < 0.3) else 4          # keep "0cm" clear of the baffle line
                o.append(f'<text x="{x + px * 12:.1f}" y="{y + py * 12 + dy:.1f}" text-anchor="{anchor}" fill="var(--fg)" font-size="12" font-family="var(--mono)" '
                         f'stroke="var({"--fig-cone" if dcm < 0 else "--surface"})" stroke-width="4" stroke-linejoin="round" paint-order="stroke">{lab}</text>')
        nx, ny = tx + ux * d1 * scale, ty + uy * d1 * scale
        o.append(f'<g transform="translate({nx:.1f},{ny:.1f}) rotate({ang})"><rect x="-9" y="0" width="18" height="16" rx="5" fill="var(--fig-surround)" {INK}/>'
                 f'<rect x="-6" y="16" width="12" height="56" rx="3" fill="var(--fig-frame)" {INK}/></g>')
        o.append(f'<text x="{bx}" y="238" text-anchor="middle" fill="var(--fg)" font-size="13" font-weight="600">{label}</text>')
        o.append('</svg>')
        return ''.join(o)

    on_axis = above('On axis', 0, 0, 1, 0, [(-2, '-2cm'), (0, '0cm'), (2, '2cm'), (5, '5cm')], 1)
    turned = above('Turned 45°', 45, -k, k, 45, [(0, ''), (2, '2cm'), (5, '5cm')], -1)
    return f'<div class="figrow">{front}{on_axis}{turned}</div>'


if __name__ == '__main__':
    print(len(impedance_charts()[0]))
