"""Overlay check: housing outlines over the photo.  python ov.py out.jpg key... [--crop=x,y,w,h]"""
import os, subprocess, sys
from cfg import CFG
from spk import wp
args = [a for a in sys.argv[1:] if not a.startswith('--')]
tiles = []
for k in args[1:]:
    t = wp(k + '_ovr.png')
    subprocess.run(['magick', wp(k + '_frame2.png'), '-gamma', str(CFG[k].get('gamma', 1.0)), '-resize', '1400x1400', '(', '-background', 'none', wp(k + '_ov.svg'), ')', '-composite', '-resize', '760x760', t], check=True)
    tiles.append(t)
subprocess.run(['magick', 'montage', *tiles, '-tile', '2x', '-geometry', '+3+3', '-quality', '88', args[0]], check=True)
