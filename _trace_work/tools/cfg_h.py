"""Label bases, titles and housings. Imported at the end of cfg.py.
Units: normalised (rim radius 460). Angles: degrees clockwise from 12 o'clock.
Ops: see bld.housing_svg. 'lugs'/'dot'/'poly' use the 12 o'clock frame (y negative = towards the rim) and are then rotated."""

SILV = '#c9ccd1'


def apply(CFG, L):
    META = {
        'v30': ('speaker-celestion-vintage30', 'Celestion Vintage 30'), 'f25': ('speaker-fane-f25', 'Fane F25'), 'pb': ('speaker-fane-purpleback', 'Fane Purpleback'),
        'silverbird': ('speaker-jensen-silverbird', 'Jensen Silverbird'), 'tornado': ('speaker-jensen-tornado', 'Jensen Tornado'), 'dv77': ('speaker-eminence-dv77', 'Eminence DV-77'),
        'reaper': ('speaker-wgs-reaper-hp', 'Warehouse Reaper HP'), 'hesu': ('speaker-hesu-demon', 'Hesu Demon'), 'lcfr': ('speaker-fane-lcfr150', 'Fane LCFR-150'),
        'bluemarvel': ('speaker-peavey-blue-marvel', 'Peavey Blue Marvel'), 'c1235': ('speaker-jensen-ch12-35', 'Jensen CH 12/35'), 'g12k': ('speaker-celestion-g12k100', 'Celestion G12K-100'),
        'sheffield': ('speaker-peavey-sheffield-xxx', 'Peavey Sheffield Triple XXX'),
    }
    for k, (f, t) in META.items():
        CFG[k].update(file=f, title=t)

    L('v30', base=[(1.0195, '#161618')])
    L('f25', base=[(1.0, '#cfd6db'), (0.957, '#f1edd9')])
    L('pb', base=[(1.0, '#5b2e5f')], pole=[(0.327, '#b9c0b6'), (0.125, '#3b3a37')])
    L('lcfr', base=[(1.0, '#968878')])
    L('bluemarvel', base=[(1.0, '#10161f')])
    L('silverbird', base=[(1.0, '#d3d0b6'), (0.686, '#b7b8b4', 1)])
    L('tornado', base=[(1.0, '#e9e8e1'), (0.776, '#8296cc', 1)])
    L('dv77', base=[(1.0, '#19191a')])
    L('reaper', base=[(1.0, '#efd08a')])
    L('hesu', base=[(1.0, '#cfd3cf'), (0.943, '#2e2827', 1)])
    L('c1235', base=[(1.0, '#e9dfd0')])
    L('g12k', base=[(1.0, '#e4e3df')], pole=[(0.215, '#b9beb8'), (0.12, '#9da39c'), (0.045, '#6d7f86')])
    L('sheffield', base=[(1.0, '#e3e4dc'), (0.945, '#c9cacb', 1)])

    H = {}
    W = {}

    # --- Celestion Vintage 30
    H['v30'] = [('outline', '#bdb07f'), ('disc', 420, '#aa9e6e'), ('line', 403), ('holes', 4, 441, 7.5, 45, '#8d8a80'), ('windows', '#1c1d21'),
                ('rect', 0, 302, 164, 18, '#d9d3bd'), ('lugs', 0, -321, 43, 25, 21), ('disc', 277, '#57585b'), ('disc', 267, '#c9d3c8')]
    W['v30'] = dict(thr=60, rmin=268, rmax=432, groups=[(90, [90, 270]), (180, [180, 0])])

    # --- Fane F25
    H['f25'] = [('outline', '#ece6cf'), ('line', 442), ('line', 424), ('disc', 404, '#e4dec6'), ('holes', 4, 441, 9, 45, '#8b8b88'), ('windows', '#1f2023')]
    H['f25'] += [('dot', a, sx * 26, -270, 2.8, '#55554f', 'ns') for a in (0, 90, 270) for sx in (-1, 1)]
    H['f25'] += [('poly', 180, [(-90, -266), (90, -266), (66, -300), (-66, -300)], '#26272a'), ('dot', 180, -28, -274, 4, '#b9bcc0'), ('dot', 180, 28, -274, 4, '#b9bcc0'),
                 ('lugs', 180, -320, 52, 23, 52), ('dot', 180, 18, -308, 10, '#2f8f57'), ('dot', 180, -18, -308, 10, '#c9302c'),
                 ('line', 264), ('disc', 237.5, '#4c4e53')]
    W['f25'] = dict(thr=60, rmin=240, rmax=432, groups=[(90, [90, 270]), (0, [0, 180])])

    # --- Fane purpleback (cast frame: segmented gasket rim with four mounting ears, eight flat spokes)
    FR = '#1f2023'
    H['pb'] = [('pbrim', FR), ('line', 444), ('holes', 4, 484, 6.5, 45, '#8d8d8a'), ('disc', 425, '#36373b'), ('line', 395), ('line', 360),
               ('spokes', 8, 22.5, 285, 428, 78, 96, FR),
               ('poly', 0, [(-95, -392), (95, -392), (40, -297), (-40, -297)], '#141416'), ('lugs', 0, -352, 51, 24, 42),
               ('dot', 0, -22, -315, 14, '#d8402f'), ('dot', 0, 14, -327, 11, '#2f9a5e'),
               ('disc', 299, '#c4cac0'), ('line', 289)]

    # --- Jensen Silverbird / Tornado (same six-window frame)
    JF, JC = '#2c2d30', '#1a1c20'
    jwin = dict(mode='param', shapes=[dict(p=(290, 390, 20, 19.5, 20), at=[0, 60, 120, 180, 240, 300])])
    H['silverbird'] = [('outline', JF), ('line', 428), ('holes', 8, 453, 5.5, 0, '#9b9a94'), ('windows', JC), ('lugs', 0, -310, 39, 22, 18), ('disc', 262, '#202124')]
    W['silverbird'] = jwin
    H['tornado'] = [('outline', JF), ('line', 428), ('holes', 8, 453, 5.5, 0, '#9b9a94'), ('windows', JC), ('lugs', 0, -312, 42, 22, 18),
                    ('disc', 283, JF), ('disc', 250, '#27282b'), ('disc', 205, '#1f2023')]
    W['tornado'] = jwin

    # --- Eminence DV-77
    EF = '#2b2e33'
    H['dv77'] = [('outline', EF), ('holes', 8, 442, 6, 0, '#a5a39c'), ('windows', '#1b1d21'),
                 ('rect', 0, 328, 64, 46, '#34363a'), ('dot', 0, 0, -318, 6, '#b9bcc0'), ('lugs', 0, -366, 35, 24, 44),
                 ('disc', 276, '#1d1e21'), ('disc', 266, '#c3c6c4')]
    W['dv77'] = dict(mode='param', shapes=[dict(p=(294, 397, 19.5, 18, 22), at=[0, 60, 120, 180, 240, 300])])
    CFG['dv77']['outline'] = ('dark', 165, 3.0)

    # --- Warehouse Reaper HP (gloss black, the cone reads lighter than the frame)
    H['reaper'] = [('outline', '#161718'), ('line', 422), ('line', 398), ('holes', 8, 444, 7.5, 0, '#8f8d86'), ('windows', '#2c2d30'),
                   ('rect', 0, 302, 156, 12, '#b9b6a8'), ('lugs', 0, -314, 38, 22, 18), ('disc', 262, '#c5c9c6')]
    W['reaper'] = dict(mode='param', shapes=[dict(p=(262, 372, 31, 30, 24), at=[0, 90, 180, 270])])

    # --- Hesu Demon
    H['hesu'] = [('outline', '#272829'), ('line', 420), ('holes', 4, 446, 7, 45, '#9b9a94'), ('windows', '#18191b'),
                 ('rect', 0, 338, 140, 18, SILV), ('dot', 0, 0, -338, 5, '#8a8d92'), ('lugs', 0, -358, 35, 20, 22), ('disc', 290, '#333436')]
    W['hesu'] = dict(mode='param', shapes=[dict(p=(288, 374, 33, 30, 20), at=[0, 90, 180, 270])])

    # --- Fane LCFR-150 (matte gasket rim with ears, gloss pressed basket)
    H['lcfr'] = [('outline', '#3a3b3d'), ('disc', 425, '#131415'), ('holes', 8, 452, 5.5, 0, '#a09f99'), ('windows', '#2b2c2f')]
    H['lcfr'] += [('dot', a, sx * 25, -268, 2.8, '#6b6b68', 'ns') for a in (90, 270) for sx in (-1, 1)]
    H['lcfr'] += [('rect', 180, 286, 96, 30, '#3a3b3e'), ('dot', 180, -22, -286, 4, '#b9bcc0'), ('dot', 180, 22, -286, 4, '#b9bcc0'), ('lugs', 180, -325, 44, 30, 22),
                  ('line', 256), ('disc', 236, '#222324')]
    W['lcfr'] = dict(mode='param', shapes=[dict(p=(262, 380, 34, 36, 26), at=[0, 90, 180, 270])])
    CFG['lcfr']['outline'] = ('dark', 175, 3.0)

    # --- Peavey Blue Marvel
    BF = '#2b2c2f'
    H['bluemarvel'] = [('outline', BF), ('line', 425), ('line', 402), ('holes', 8, 447, 7, 0, '#9b9a94'), ('windows', '#1b1c1f')]
    H['bluemarvel'] += [('rect', a, 318, 50, 30, '#202124', 4) for a in (45, 135, 225, 315)]
    H['bluemarvel'] += [('rect', 90, 305, 92, 36, '#1b1c1e'), ('lugs', 90, -338, 34, 24, 26), ('disc', 262, '#1c1d20'), ('disc', 228, '#b7bcc0')]
    W['bluemarvel'] = dict(mode='param', shapes=[dict(p=(287, 350, 27, 25, 18), at=[0, 180]), dict(p=(268, 369, 30, 29, 22), at=[90, 270])])

    # --- Jensen CH 12/35 (ribbed vintage-style basket with concentric slots)
    CF, RIB = '#40595f', '#4d6a70'
    six = [60, 120, 180, 240, 300]
    H['c1235'] = [('outline', CF), ('line', 432), ('holes', 8, 452, 5.5, 0, '#a9aaa4'), ('windows', '#2a2b2f')]
    H['c1235'] += [('rect', a, 335, 14, 190, RIB, 7) for a in (30, 90, 150, 210, 270, 330)]
    H['c1235'] += [('lugs', 0, -288, 36, 22, 18), ('disc', 240, CF), ('line', 200), ('disc', 150, '#34494e'), ('disc', 140, '#b9bdb8')]
    W['c1235'] = dict(mode='param', shapes=[dict(p=(350, 405, 21, 21, 26), at=six), dict(p=(296, 336, 21, 21, 19), at=six), dict(p=(250, 280, 19, 19, 14), at=six),
                                            dict(p=(342, 392, 21, 21, 24), at=[0]), dict(p=(264, 312, 22, 22, 22), at=[0])])

    # --- Celestion G12K-100 (zinc-plated)
    H['g12k'] = [('outline', '#c3cace'), ('disc', 432, '#9aa4aa'), ('line', 410), ('holes', 4, 442, 8, 45, '#3b3c3e'), ('windows', '#1c1d20'),
                 ('rect', 0, 318, 150, 14, '#c9c5b4'), ('lugs', 0, -332, 42, 24, 20), ('disc', 270, '#3a3b3d')]
    W['g12k'] = dict(thr=60, rmin=272, rmax=432, groups=[(90, [90, 270]), (180, [180, 0])])

    # --- Peavey Sheffield (chrome)
    H['sheffield'] = [('outline', '#d4d8da'), ('disc', 430, '#b9bec2'), ('line', 405), ('holes', 8, 436, 7, 0, '#55575a'), ('windows', '#1b1c1f'),
                      ('rect', 45, 318, 70, 56, '#222325', 4), ('lugs', 45, -346, 24, 22, 28), ('disc', 283, '#8b9196'), ('disc', 271, '#2c2d30')]
    W['sheffield'] = dict(rmin=284, rmax=432, groups=[(105, [45, 105, 165, 225, 285, 345])])

    for k in CFG:
        CFG[k]['h'] = H[k]
        if k in W:
            CFG[k]['win'] = W[k]
