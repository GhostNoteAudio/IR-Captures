"""Inline SVG drawings of the 1×12 cabinet for the information page, in the style of infofig.py (colours from the page's CSS tokens).

The layout comes from the cabinet's CAD model (cab.step, "Speaker Enclosure v23"): a shell of four panels, a baffle set back from
the front edge, a back panel set in from the rear edge, 18 mm battens behind the baffle, in front of the back panel and along the
four long edges, a 283 mm speaker cutout in the middle of the baffle with eight fixing holes on a 297 mm circle, and two ports
60 mm in from the sides and 51 mm up from the floor, each with an 80 mm flange.

The sizes that are written on the drawings are the cabinet as it was built, which differ a little from the model:
internal 454 × 368 × 255 mm, 12 mm plywood throughout, two 61 mm ports with pipes 160 mm deep.
"""
import math

# ---- as built (mm) ----
W, H, D = 454, 368, 255         # internal width, height, depth
T = 12                          # plywood
PORT, PIPE = 61, 160            # port diameter; pipe depth from the front of the baffle
# ---- from the model (mm) ----
RECESS, REAR = 28, 5            # baffle behind the front edge of the shell; back panel in from the rear edge
BATTEN = 18
CUTOUT, BOLT_CIRCLE = 283, 297
PORT_IN, PORT_UP, FLANGE, PORT_HOLE = 60, 51, 80, 65    # port centre from the side wall and the floor; flange; hole in the baffle
LENGTH = RECESS + T + D + T + REAR                       # the shell, front edge to rear edge

INK = 'stroke="var(--fig-ink)" stroke-width="1.5"'
THIN = 'stroke="var(--fig-ink)" stroke-width="1"'
DIM = 'stroke="var(--accent)" stroke-width="1.2" fill="none"'
EXT = 'stroke="var(--muted)" stroke-width="1" fill="none"'
CENTRE = 'stroke="var(--muted)" stroke-width="0.8" stroke-dasharray="9 3 2 3" fill="none"'


def _arrow(x, y, dx, dy, size=7.0, half=2.6):
    """A filled arrowhead with its tip at (x, y), pointing along (dx, dy)."""
    n = math.hypot(dx, dy)
    dx, dy = dx / n, dy / n
    bx, by = x - dx * size, y - dy * size
    return (f'<path d="M{x:.1f},{y:.1f} L{bx - dy * half:.1f},{by + dx * half:.1f} L{bx + dy * half:.1f},{by - dx * half:.1f} Z" '
            f'fill="var(--accent)" stroke="none"/>')


def _dim(x1, y1, x2, y2):
    """A dimension line with an arrowhead at each end."""
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {DIM}/>'
            + _arrow(x1, y1, x1 - x2, y1 - y2) + _arrow(x2, y2, x2 - x1, y2 - y1))


def _text(x, y, s, anchor='middle', halo='--surface', rotate=None):
    turn = f' transform="rotate({rotate} {x:.1f} {y:.1f})"' if rotate is not None else ''
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" fill="var(--fg)" font-size="12" font-family="var(--mono)" '
            f'stroke="var({halo})" stroke-width="4" stroke-linejoin="round" paint-order="stroke"{turn}>{s}</text>')


def _title(x, s):
    return f'<text x="{x}" y="292" text-anchor="middle" fill="var(--fg)" font-size="13" font-weight="600">{s}</text>'


def _note(x, y, s, anchor='middle'):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" fill="var(--muted)" font-size="11">{s}</text>'


def _rect(x, y, w, h, fill, stroke=INK, extra=''):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="var({fill})" {stroke}{extra}/>'


def view_3d():
    """The cabinet seen from the front left and a little above: the front, the left side and the top."""
    k = 0.38
    ew = (k * math.cos(math.radians(14)), -k * math.sin(math.radians(14)))                  # one mm to the right
    ed = (-k * 0.7 * math.cos(math.radians(38)), -k * 0.7 * math.sin(math.radians(38)))     # one mm towards the back
    eh = (0.0, -k)                                                                          # one mm up
    ox, oy = 88.0, 262.0                                                                     # the front bottom left corner
    OW, OH = W + 2 * T, H + 2 * T
    P = lambda w, d, h: (ox + w * ew[0] + d * ed[0] + h * eh[0], oy + w * ew[1] + d * ed[1] + h * eh[1])
    poly = lambda pts, fill: (f'<path d="M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + f' Z" fill="var({fill})" {INK} stroke-linejoin="round"/>')
    NS = ' vector-effect="non-scaling-stroke"'

    def back(mm):
        """The shift, in the front plane's own millimetres, that puts a shape mm further back."""
        dw = mm * ed[0] / ew[0]
        return dw, (mm * ed[1] - dw * ew[1]) / eh[1]

    o = ['<svg class="f-cab-3d" viewBox="0 0 290 300" role="img" aria-label="The 1×12 cabinet seen from the front left">']
    o.append(poly([P(0, 0, 0), P(0, LENGTH, 0), P(0, LENGTH, OH), P(0, 0, OH)], '--fig-surround'))
    o.append(poly([P(0, 0, OH), P(0, LENGTH, OH), P(OW, LENGTH, OH), P(OW, 0, OH)], '--fig-cone'))
    # everything on the front is drawn in millimetres (across, up) and laid into the view by one matrix
    o.append(f'<g transform="matrix({ew[0]:.5f} {ew[1]:.5f} {eh[0]:.5f} {eh[1]:.5f} {ox} {oy})" stroke-linejoin="round">')
    o.append(f'<clipPath id="cab-opening"><rect x="{T}" y="{T}" width="{W}" height="{H}"/></clipPath>')
    o.append(_rect(0, 0, OW, OH, '--fig-frame', extra=NS))
    o.append(_rect(T, T, W, H, '--fig-cone', extra=NS))             # the inside of the right and bottom panels, in front of the baffle
    bw, bh = back(RECESS)
    o.append(f'<line x1="{T + W}" y1="{T}" x2="{T + W + bw:.2f}" y2="{T + bh:.2f}" {INK}{NS}/>')
    o.append(f'<g clip-path="url(#cab-opening)"><g transform="translate({bw:.2f} {bh:.2f})">')
    o.append(_rect(T, T, W, H, '--fig-surround', extra=NS))
    tw, th = back(T)                                                # the back of the baffle, for the edge of each hole
    cx, cy = T + W / 2, T + H / 2
    o.append(f'<clipPath id="cab-cutout"><circle cx="{cx}" cy="{cy}" r="{CUTOUT / 2}"/></clipPath>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{CUTOUT / 2}" fill="var(--fig-cone)" {INK}{NS}/>')
    o.append(f'<circle cx="{cx + tw:.2f}" cy="{cy + th:.2f}" r="{CUTOUT / 2}" fill="var(--fig-cap)" {THIN}{NS} clip-path="url(#cab-cutout)"/>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{CUTOUT / 2}" fill="none" {INK}{NS}/>')
    for px in (T + PORT_IN, T + W - PORT_IN):
        py = T + PORT_UP
        o.append(f'<circle cx="{px}" cy="{py}" r="{FLANGE / 2}" fill="var(--fig-cone)" {INK}{NS}/>')
        o.append(f'<circle cx="{px}" cy="{py}" r="{PORT / 2}" fill="var(--fig-cap)" {INK}{NS}/>')
    o.append('</g></g></g>')
    o.append(_title(145, '1×12 cabinet'))
    o.append('</svg>')
    return ''.join(o)


def view_front():
    """Front elevation with the internal width and height and the ports."""
    s = 0.5
    ox, oy = 62.0, 22.0                                         # the top left corner of the shell
    X = lambda w: ox + (T + w) * s                              # w: mm from the inside of the left panel
    Y = lambda h: oy + (T + H - h) * s                          # h: mm up from the floor of the cabinet
    right, bottom = ox + (W + 2 * T) * s, oy + (H + 2 * T) * s
    o = ['<svg class="f-cab-front" viewBox="0 0 350 300" role="img" aria-label="Front of the 1×12 cabinet: 454 mm wide and 368 mm high inside, with two 61 mm ports">']
    o.append(_rect(ox, oy, (W + 2 * T) * s, (H + 2 * T) * s, '--fig-frame', extra=f' rx="{T * s}"'))
    o.append(_rect(X(0), Y(H), W * s, H * s, '--fig-surround'))
    cx, cy = X(W / 2), Y(H / 2)
    o.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{CUTOUT / 2 * s:.2f}" fill="var(--fig-cap)" {INK}/>')
    for i in range(8):
        a = math.radians(45 * i)
        o.append(f'<circle cx="{cx + BOLT_CIRCLE / 2 * s * math.cos(a):.1f}" cy="{cy + BOLT_CIRCLE / 2 * s * math.sin(a):.1f}" r="1.5" fill="var(--fig-cap)" {THIN}/>')
    reach = CUTOUT / 2 * s + 9                                  # centre lines of the cutout
    o.append(f'<line x1="{cx - reach:.1f}" y1="{cy:.1f}" x2="{cx + reach:.1f}" y2="{cy:.1f}" {CENTRE}/>')
    o.append(f'<line x1="{cx:.1f}" y1="{cy - reach:.1f}" x2="{cx:.1f}" y2="{cy + reach:.1f}" {CENTRE}/>')
    for w in (PORT_IN, W - PORT_IN):
        o.append(f'<circle cx="{X(w):.1f}" cy="{Y(PORT_UP):.1f}" r="{FLANGE / 2 * s:.2f}" fill="var(--fig-cone)" {INK}/>')
        o.append(f'<circle cx="{X(w):.1f}" cy="{Y(PORT_UP):.1f}" r="{PORT / 2 * s:.2f}" fill="var(--fig-cap)" {INK}/>')
    # internal width, below
    yd = bottom + 22
    for x in (X(0), X(W)):
        o.append(f'<line x1="{x:.1f}" y1="{bottom + 3:.1f}" x2="{x:.1f}" y2="{yd + 4:.1f}" {EXT}/>')
    o.append(_dim(X(0), yd, X(W), yd))
    o.append(_text((X(0) + X(W)) / 2, yd - 5, str(W)))
    # internal height, on the left
    xd = ox - 22
    for y in (Y(0), Y(H)):
        o.append(f'<line x1="{ox - 3:.1f}" y1="{y:.1f}" x2="{xd - 4:.1f}" y2="{y:.1f}" {EXT}/>')
    o.append(_dim(xd, Y(H), xd, Y(0)))
    o.append(_text(xd - 5, (Y(0) + Y(H)) / 2, str(H), rotate=-90))
    # the ports: a leader from the right one
    k = math.sqrt(0.5)
    px, py = X(W - PORT_IN) + PORT / 2 * s * k, Y(PORT_UP) + PORT / 2 * s * k
    ex, ey = right + 16, py + (right + 16 - px)
    o.append(f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" {DIM}/>' + _arrow(px, py, -1, -1))
    o.append(_text(346, ey + 15, f'2 × Ø{PORT}', anchor='end'))
    o.append(_title((ox + right) / 2, 'Front'))
    o.append('</svg>')
    return ''.join(o)


def view_section():
    """A vertical cut from front to back through one of the ports, seen from the side."""
    s = 0.5
    ox, oy = 37.0, 22.0                                         # the top front corner of the shell
    X = lambda d: ox + d * s                                    # d: mm back from the front edge of the shell
    Y = lambda h: oy + (T + H - h) * s                          # h: mm up from the floor of the cabinet
    inside, back = RECESS + T, RECESS + T + D                   # the rear face of the baffle; the front face of the back panel
    b = BATTEN
    o = ['<svg class="f-cab-side" viewBox="0 0 230 300" role="img" aria-label="Section through a port: 255 mm deep inside, 12 mm panels, a port pipe 160 mm deep">']
    o.append(_rect(X(0), Y(H), LENGTH * s, H * s, '--fig-cap'))                                     # the far side panel, seen from inside
    # battens against the far side, beyond the cut
    for d, h, dw, dh in ((inside, b, b, H - 2 * b), (back - b, b, b, H - 2 * b), (inside + b, 0, D - 2 * b, b), (inside + b, H - b, D - 2 * b, b)):
        o.append(_rect(X(d), Y(h + dh), dw * s, dh * s, '--fig-cone', THIN))
    # the port pipe, cut along its length
    top, low = Y(PORT_UP + PORT_HOLE / 2), Y(PORT_UP - PORT_HOLE / 2)
    o.append(f'<rect x="{X(RECESS):.2f}" y="{top:.2f}" width="{PIPE * s:.2f}" height="{low - top:.2f}" fill="var(--fig-cap)" stroke="none"/>')
    for y in (top, low):
        o.append(f'<line x1="{X(RECESS) - 1:.2f}" y1="{y:.2f}" x2="{X(RECESS + PIPE):.2f}" y2="{y:.2f}" {INK}/>')
    for y0, y1 in ((Y(PORT_UP + FLANGE / 2), top), (low, Y(PORT_UP - FLANGE / 2))):
        o.append(f'<line x1="{X(RECESS) - 1:.2f}" y1="{y0:.2f}" x2="{X(RECESS) - 1:.2f}" y2="{y1:.2f}" stroke="var(--fig-ink)" stroke-width="2"/>')
    # the parts the cut goes through: battens, then the plywood
    for d in (inside, back - b):
        for h in (0, H - b):
            o.append(_rect(X(d), Y(h + b), b * s, b * s, '--fig-surround'))
    o.append(_rect(X(0), oy, LENGTH * s, T * s, '--fig-frame'))                                     # top
    o.append(_rect(X(0), Y(0), LENGTH * s, T * s, '--fig-frame'))                                   # bottom
    o.append(_rect(X(RECESS), Y(H), T * s, top - Y(H), '--fig-frame'))                              # baffle, above the port
    o.append(_rect(X(RECESS), low, T * s, Y(0) - low, '--fig-frame'))                               # baffle, below the port
    o.append(_rect(X(back), Y(H), T * s, H * s, '--fig-frame'))                                     # back
    # internal depth
    yd = Y(250)
    o.append(_dim(X(inside), yd, X(back), yd))
    o.append(_text((X(inside) + X(back)) / 2, yd - 5, str(D), halo='--fig-cap'))
    # pipe depth, along the middle of the pipe
    ya = Y(PORT_UP)
    o.append(_dim(X(RECESS), ya, X(RECESS + PIPE), ya))
    o.append(_text((X(inside) + X(RECESS + PIPE)) / 2, ya - 3.5, str(PIPE), halo='--fig-cap'))
    # panel thickness, on the top panel
    xt = X(205)
    o.append(f'<line x1="{xt:.1f}" y1="{oy - 15:.1f}" x2="{xt:.1f}" y2="{oy:.1f}" {DIM}/>' + _arrow(xt, oy, 0, 1))
    o.append(f'<line x1="{xt:.1f}" y1="{oy + T * s + 15:.1f}" x2="{xt:.1f}" y2="{oy + T * s:.1f}" {DIM}/>' + _arrow(xt, oy + T * s, 0, -1))
    o.append(_text(xt + 7, oy - 6, str(T), anchor='start'))
    o.append(_note(X(0), Y(0) + T * s + 14, 'front', 'start'))
    o.append(_note(X(LENGTH), Y(0) + T * s + 14, 'back', 'end'))
    o.append(_title(ox + LENGTH * s / 2, 'Section through a port'))
    o.append('</svg>')
    return ''.join(o)


def cabinet_drawings():
    return f'<div class="figrow">{view_3d()}{view_front()}{view_section()}</div>'


if __name__ == '__main__':
    print(len(cabinet_drawings()))
