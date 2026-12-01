"""Prepare the Eminence Karnivore reference (a rear-view product image supplied by the user, ref/karnivore.webp) for the drawing scripts.

The other speakers come from the user's own photos and go through spk.py (find the rim, level it on the mounting holes). This image is
already square-on and level, so this script only measures the rim and label circles and writes the same intermediate files:
  w2/karnivore_frame.png   rim radius 460 in a 1000 px square
  w2/karnivore_label.png   label radius LR in an LS px square
  w2/karnivore.json        label radius in frame units (lr)
Usage: python karnivore_prep.py [label_cx label_cy label_r]   (label circle in frame px; omit to only make the frame and its grid)
"""
import math, os, subprocess, sys
import numpy as np
from tracelib import load_rgb, blur
from spk import wp, state, RN, FS, LS, LR, HERE

SRC = os.path.join(HERE, 'ref', 'karnivore.webp')
full = wp('karnivore_full.png')
if not os.path.exists(full):
    subprocess.run(['magick', SRC, '-background', 'white', '-alpha', 'remove', '-alpha', 'off', full], check=True)
rgb = load_rgb(full)
obj = blur((rgb.min(2) < 235).astype(np.float32), 1.0) > 0.5          # anything that is not the white ground
ys, xs = np.nonzero(obj)
cx, cy = (xs.min() + xs.max()) / 2.0, (ys.min() + ys.max()) / 2.0
for _ in range(4):                                                    # rim radius along rays between the mounting holes
    rr, pts = [], []
    for a in np.arange(11.25, 360, 22.5):
        if abs((a % 45) - 22.5) > 12:
            continue
        dx, dy = math.sin(math.radians(a)), -math.cos(math.radians(a))
        t = np.arange(0, max(rgb.shape))
        px, py = (cx + dx * t).astype(int), (cy + dy * t).astype(int)
        ok = (px >= 0) & (py >= 0) & (px < rgb.shape[1]) & (py < rgb.shape[0])
        inside = np.nonzero(obj[py[ok], px[ok]])[0]
        r = float(inside.max())
        rr.append(r)
        pts.append((cx + dx * r, cy + dy * r))
    pts = np.array(pts)
    A = np.c_[2 * pts, np.ones(len(pts))]
    sol, *_ = np.linalg.lstsq(A, (pts ** 2).sum(1), rcond=None)
    cx, cy = float(sol[0]), float(sol[1])
    R = float(math.sqrt(sol[2] + cx * cx + cy * cy))
print(f'rim: centre ({cx:.1f}, {cy:.1f}) radius {R:.1f} of image {rgb.shape[1]}x{rgb.shape[0]}')
S = RN / R


def srt(px, py, scale, size, out):
    subprocess.run(['magick', full, '-virtual-pixel', 'white', '-define', f'distort:viewport={size}x{size}+0+0', '-filter', 'Lanczos',
                    '-distort', 'SRT', f'{px:.2f},{py:.2f} {scale:.6f} 0 {size / 2},{size / 2}', '+repage', out], check=True)


srt(cx, cy, S, FS, wp('karnivore_frame.png'))
grid = ['-stroke', 'rgba(0,255,255,0.7)', '-fill', 'none', '-strokewidth', '1']
for r in range(50, 500, 50):
    grid += ['-draw', f'circle 500,500 500,{500 - r}']
for a in range(0, 360, 15):
    x, y = 500 + 480 * math.sin(math.radians(a)), 500 - 480 * math.cos(math.radians(a))
    grid += ['-draw', f'line 500,500 {x:.1f},{y:.1f}']
subprocess.run(['magick', wp('karnivore_frame.png'), '-resize', '1400x1400'] + [g.replace('500,500', '700,700') if False else g for g in []] + ['-quality', '88', wp('karnivore_frame_view.jpg')], check=True)
subprocess.run(['magick', wp('karnivore_frame.png')] + grid + ['-resize', '1400x1400', '-quality', '88', wp('karnivore_frame_grid.jpg')], check=True)
state('karnivore', fcx=cx, fcy=cy, fR=R, fdelta=0.0)

if len(sys.argv) >= 4:
    lx, ly, lr = (float(v) for v in sys.argv[1:4])
    px, py, lr_full = cx + (lx - 500) / S, cy + (ly - 500) / S, lr / S
    srt(px, py, LR / lr_full, LS, wp('karnivore_label.png'))
    subprocess.run(['magick', wp('karnivore_label.png'), '-resize', '900x900', '-stroke', 'rgba(255,255,0,0.6)', '-fill', 'none',
                    '-draw', 'line 0,450 900,450 line 450,0 450,900', '-draw', f'circle 450,450 450,{450 - 900 * LR / LS / 1:.1f}', '-quality', '88', wp('karnivore_label_view.jpg')], check=True)
    state('karnivore', lx=lx, ly=ly, lr=lr, lpx=px, lpy=py, lr_full=lr_full, leps=0.0)
    print(f'label: frame ({lx}, {ly}) r {lr} -> source ({px:.1f}, {py:.1f}) r {lr_full:.1f}')
