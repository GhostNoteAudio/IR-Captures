"""Second-pass corrections, applied after cfg_h. Imported at the end of cfg.py."""


def apply(CFG, L):
    # --- labels
    L('hesu', zones=[dict(r=(0, 0.94), k=3, map=['dark', 'beige', 'dark'], bg='dark', fills=dict(beige='#e3d3c0'), min_area=8, eps=0.5, fat=0.0)])
    L('dv77', zones=[dict(r=(0, 0.985), k=3, map=['bg', 'ink', 'bg'], bg='bg', fills=dict(ink='#ecebe6'), min_area=22, fat=6)])
    L('c1235', c=(495.4, 486.3), r=134, fit=False,
      zones=[dict(r=(0, 0.985), k=4, map=['blue', 'dark', 'paper', 'dark'], bg='paper', order=['blue', 'dark'], fills=dict(blue='#3a9fe6', dark='#1f232b'), min_area=8)])
    L('bluemarvel', base=[(1.0, 'grad')], grad=[(0, '#0c0f14'), (0.42, '#0f2136'), (0.72, '#16508a'), (1, '#2a86cf')],
      zones=[dict(r=(0, 0.985), k=6, map=['bg', 'white', 'bg', 'bg', 'bg', 'bg'], bg='bg', fills=dict(white='#f3f6f6'), min_area=14, fat=4.0),
             dict(r=(0, 0.985), box=(-0.66, -0.40, 0.56, -0.02), k=6, map=['bg', 'bg', 'blue', 'bg', 'bg', 'bg'], bg='bg', fills=dict(blue='#2f93d8'), min_area=14, fat=3.0)])
    L('silverbird', zones=[
        dict(r=(0, 0.682), k=5, flat=45),
        dict(r=(0.69, 0.985), kind='adapt', fill='#5a5a58', pre=1.8, min_range=70, min_area=14)])
    L('reaper', zones=[dict(r=(0, 0.985), k=8)])

    # --- housings
    h = CFG['pb']['h']
    for i, op in enumerate(h):
        if op[0] == 'line' and op[1] == 444:
            h[i] = ('line', 440)
        elif op[0] == 'holes':
            h[i] = ('holes', 4, 475, 6, 45, '#8d8d8a')
        elif op[0] == 'disc' and op[1] == 425:
            h[i] = ('disc', 438, '#36373b')
        elif op[0] == 'line' and op[1] == 395:
            h[i] = ('line', 402)
        elif op[0] == 'line' and op[1] == 360:
            h[i] = ('line', 366)
        elif op[0] == 'spokes':
            h[i] = ('spokes', 8, 22.5, 285, 441, 80, 98, '#1f2023')

    CFG['dv77'].pop('outline', None)
    CFG['dv77']['h'] = [('ears', 8, 0, 453, 15, '#2b2e33')] + [op if op[0] != 'holes' else ('holes', 8, 451, 5.5, 0, '#a5a39c') for op in CFG['dv77']['h']]
    CFG['hesu']['win'] = dict(mode='param', shapes=[dict(p=(312, 372, 28, 28, 18), at=[0, 90, 180, 270])])
