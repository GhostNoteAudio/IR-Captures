"""Rasterise SVGs with ImageMagick/rsvg for checking.  python render.py <size> <out.jpg> <svg-or-key>... [--photo] [--bg=#f1ede4] [--crop=x,y,w,h (units, -500..500)]"""
import os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = 'C:/Src/GhostNote/IR Captures'


def portable(svg):
    # old files used a <style> block with descendant selectors, which rsvg ignores
    if '<style>' in svg:
        svg = re.sub(r'<style>.*?</style>', '', svg)
        svg = svg.replace('<g class="h">', '<g class="h" stroke="#1b1a17" stroke-width="2.4" stroke-linejoin="round">')
        svg = svg.replace('class="thin soft"', 'stroke-width="1.3" stroke-opacity=".4"').replace('class="thin"', 'stroke-width="1.3"').replace('class="ns"', 'stroke="none"').replace('class="soft"', 'stroke-opacity=".4"')
    return svg


def raster(svg_path, size, out, bg='#f1ede4', crop=None):
    svg = portable(open(svg_path, encoding='utf-8').read())
    if crop:
        x, y, w, h = crop
        svg = re.sub(r'viewBox="[^"]*"', f'viewBox="{x} {y} {w} {h}"', svg, 1)
        wpx, hpx = size, int(size * h / w)
    else:
        wpx = hpx = size
    svg = svg.replace('<svg ', f'<svg width="{wpx}" height="{hpx}" ', 1)
    tmp = out + '.tmp.svg'
    open(tmp, 'w', encoding='utf-8').write(svg)
    subprocess.run(['magick', '-background', bg, tmp, '-flatten', out], check=True)
    os.remove(tmp)


if __name__ == '__main__':
    sys.path.insert(0, HERE)
    from cfg import CFG
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    opts = dict(a[2:].split('=', 1) if '=' in a else (a[2:], '1') for a in sys.argv[1:] if a.startswith('--'))
    size, out, items = int(args[0]), args[1], args[2:]
    crop = tuple(float(v) for v in opts['crop'].split(',')) if 'crop' in opts else None
    tiles = []
    os.makedirs(os.path.join(HERE, 'view'), exist_ok=True)
    for it in items:
        key = it if it in CFG else None
        path = os.path.join(PROJ, 'graphics', CFG[key]['file'] + '.svg') if key else it
        t = os.path.join(HERE, 'view', f'_t_{os.path.basename(path)}.png')
        raster(path, size, t, opts.get('bg', '#f1ede4'), crop)
        if key and 'photo' in opts:
            ph = os.path.join(HERE, 'view', f'_p_{key}.png')
            a = ['magick', os.path.join(HERE, 'w2', key + '_frame2.png'), '-gamma', str(CFG[key].get('gamma', 1.0))]
            if crop:
                x, y, w, h = crop
                a += ['-crop', f'{int(w * 2)}x{int(h * 2)}+{int((x + 500) * 2)}+{int((y + 500) * 2)}', '+repage']
            a += ['-resize', f'{size}x', ph]
            subprocess.run(a, check=True)
            tiles.append(ph)
        tiles.append(t)
    cols = int(opts.get('cols', 2 if 'photo' in opts else min(len(tiles), 3)))
    subprocess.run(['magick', 'montage', *tiles, '-tile', f'{cols}x', '-geometry', '+3+3', '-background', '#444', '-quality', '88', out], check=True)
    print('wrote', out)
