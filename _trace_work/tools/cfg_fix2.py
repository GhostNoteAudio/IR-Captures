"""Third-pass corrections (labels re-mapped after looking at cluster previews). Imported at the end of cfg.py."""


def apply(CFG, L):
    L('c1235', zones=[dict(r=(0, 0.985), k=4, map=['paper', 'dark', 'blue', 'paper'], bg='paper', order=['blue', 'dark'],
                           fills=dict(blue='#3a9fe6', dark='#1f232b'), min_area=8)])
    L('hesu', zones=[dict(r=(0, 0.94), k=3, map=['dark', 'beige', 'dark'], bg='dark', fills=dict(beige='#e3d3c0'), min_area=12, eps=0.6, fat=0.0)])
    # Reaper: the paper sticker sits off-centre on the magnet cover; circle set by hand, colours seeded from the first clustering
    L('reaper', c=(500.6, 493.0), r=254.4, fit=False, base=[(1.0, '#efd08a')],
      zones=[dict(r=(0, 0.985),
                  seeds=[(197, 163, 121), (116, 106, 93), (204, 193, 164), (133, 121, 109), (244, 213, 145), (164, 136, 109), (234, 194, 128), (208, 115, 102)],
                  map=['ochre', 'dark', 'cream', 'slate', 'cream', 'maroon', 'cream', 'red'], bg='cream', order=['red', 'maroon', 'ochre', 'slate', 'dark'],
                  fills=dict(red='#cf4336', maroon='#7d3029', ochre='#c79a55', slate='#3d4658', dark='#23222b'), min_area=10, eps=0.5)])
    for i, op in enumerate(CFG['reaper']['h']):
        if op[0] == 'disc' and op[1] == 262:
            CFG['reaper']['h'][i] = ('disc', 267, '#c5c9c6')
    L('silverbird', base=[(1.0, '#d3d0b6'), (0.686, '#a9aaa6', 1)], zones=[
        dict(r=(0, 0.682), k=5, flat=45, map=['bg', 'white', 'dark', 'light', 'dark'], bg='bg', order=['light', 'dark', 'white'],
             fills=dict(light='#c4c5c0', dark='#7a7a78', white='#f3f2ed'), min_area=14),
        dict(r=(0.69, 0.985), kind='adapt', fill='#5a5a58', pre=2.2, min_range=95, min_area=30)])
