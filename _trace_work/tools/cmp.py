"""Label check: levelled photo crop | render, same scale.  python cmp.py key [size]"""
import subprocess, sys, json
from cfg import CFG
from spk import wp, state, LS, LR
import render
key = sys.argv[1]
size = int(sys.argv[2]) if len(sys.argv) > 2 else 760
r = CFG[key]['label'].get('draw_r') or state(key)['lr']
h = r * (LS / 2) / LR
import os
out = os.path.join(os.path.dirname(wp('x')), '..', 'view')
render.raster(os.path.join(render.PROJ, 'graphics', CFG[key]['file'] + '.svg'), size, os.path.join(out, '_c_r.png'), crop=(-h, -h, 2 * h, 2 * h))
subprocess.run(['magick', wp(key + '_label.png'), '-resize', f'{size}x{size}', os.path.join(out, '_c_p.png')], check=True)
subprocess.run(['magick', os.path.join(out, '_c_p.png'), os.path.join(out, '_c_r.png'), '+append', '-quality', '88', os.path.join(out, f'cmp_{key}.jpg')], check=True)
