"""Idealised housings (replaces the traced ones). Imported last by cfg.py.
Units: normalised (rim radius 460). Angles: degrees clockwise from 12 o'clock.
Window spec: p=(r0, r1, half-angle at r0, half-angle at r1, corner radius), sag = how much the outer corners sit below r1, at = rotation list.
Terminal parts are given in the 12 o'clock frame (y negative = towards the rim), mirrored about the axis, then rotated."""


def apply(CFG, L):
    H, W = {}, {}

    def win(*shapes):
        return dict(shapes=list(shapes))

    FOUR, SIX = [0, 90, 180, 270], [0, 60, 120, 180, 240, 300]

    # --- Celestion Vintage 30 / G12K-100: same pressed chassis, bean-shaped windows
    H['v30'] = [('outline', '#bdb07f'), ('disc', 420, '#aa9e6e'), ('line', 403), ('holes', 4, 441, 7.5, 45, '#8d8a80'), ('windows', '#1c1d21'),
                ('term', 0, dict(board=(112, -307, -266, '#c6c6c0'), marks=(34, -294), arm=(48, 36, 7, 0, -311), tab=(42, 17, 24, -307))),
                ('disc', 277, '#57585b'), ('disc', 267, '#c9d3c8')]
    W['v30'] = win(dict(p=(270, 386, 30.5, 32.3, 22), sag=19, at=FOUR))
    H['g12k'] = [('outline', '#c3cace'), ('disc', 432, '#9aa4aa'), ('line', 410), ('holes', 4, 442, 8, 45, '#3b3c3e'), ('windows', '#1c1d20'),
                 ('term', 0, dict(board=(112, -314, -262, '#c9c8c2'), marks=(34, -300), arm=(48, 36, 7, 0, -309), tab=(42, 15, 25, -314))),
                 ('disc', 270, '#3a3b3d')]
    W['g12k'] = win(dict(p=(262, 384, 30.5, 32.3, 22), sag=19, at=FOUR))

    # --- Fane F25
    H['f25'] = [('outline', '#ece6cf'), ('line', 442), ('line', 424), ('disc', 404, '#e4dec6'), ('holes', 4, 441, 9, 45, '#8b8b88'), ('windows', '#1f2023')]
    H['f25'] += [('dot', a, sx * 26, -270, 2.8, '#55554f', 'ns') for a in (0, 90, 270) for sx in (-1, 1)]
    H['f25'] += [('term', 180, dict(poly=([(46, -262), (90, -317)], '#26272a'), eyelets=[(31, -272, 6)], clamp=(52, 24, -321, -298), tab=(52, 18, 30, -319),
                                    dots=[(-19, -309, 12, 8, '#c9302c', False), (17, -309, 10, 10, '#2f8f57', True)])),
                 ('line', 264), ('disc', 237.5, '#4c4e53')]
    W['f25'] = win(dict(p=(284, 373, 28.3, 32.5, 12), sag=3, at=FOUR))

    # --- Fane purpleback: round frame with four flats (reads as a rounded square), gasket in eight pieces, eight flat spokes
    FR = '#1f2023'
    H['pb'] = [('flatrim', FR, 487, 457), ('line', 441), ('ticks', 8, 22.5, 443, 485), ('holes', 4, 474, 6.5, 45, '#8d8d8a'), ('disc', 438, '#36373b'),
               ('line', 402), ('line', 366), ('spokes', 8, 22.5, 285, 441, 80, 98, FR),
               ('term', 0, dict(poly=([(50, -290), (82, -337)], '#141416'), clamp=(52, 24, -340, -318), tab=(52, 20, 36, -340),
                                dots=[(-18, -306, 16, 9, '#e0452f', False), (15, -318, 11, 11, '#2f9a5e', True)])),
               ('disc', 299, '#c4cac0'), ('line', 289)]

    # --- Jensen Silverbird / Tornado (same six-window frame)
    JF, JC = '#2c2d30', '#1a1c20'

    def jterm(y):
        return dict(eyelets=[(36, y + 9, 5)], eyelet_fill='#0f1011', arm=(40, 48, 8, 14, y - 3), tab=(36, 16, 30, y))

    jwin = win(dict(p=(290, 390, 20, 19.5, 20), at=SIX, lip=(5, '#414247')))
    JFL, JST, JRIB = '#3a3b3f', '#1d1e21', '#3d3e43'          # flange, the step down from it, the rib pressed into each leg
    jbody = ([('outline', JFL), ('disc', 430, JST, 'thin soft'), ('disc', 416, JF, 'thin soft'), ('holes', 8, 445, 5.5, 0, '#9b9a94')]
             + [('rect', a, 356, 18, 148, JRIB, 9, 'thin soft') for a in (30, 90, 150, 210, 270, 330)] + [('windows', JC)])
    H['silverbird'] = jbody + [('term', 0, jterm(-288)), ('disc', 284, '#35363a', 'thin soft'), ('disc', 262, '#202124')]
    W['silverbird'] = jwin
    H['tornado'] = jbody + [('term', 0, jterm(-297)),
                            ('disc', 283, '#35363a', 'thin soft'), ('disc', 250, '#27282b'), ('disc', 205, '#1f2023')]
    W['tornado'] = jwin

    # --- Eminence DV-77
    EF = '#2b2e33'
    H['dv77'] = ([('outline', '#3c4046'), ('disc', 421, '#1f2125', 'thin soft'), ('disc', 411, EF, 'thin soft'), ('holes', 8, 441, 5.5, 0, '#a5a39c')]
                 + [('rect', a, 352, 16, 112, '#3a3e44', 8, 'thin soft') for a in (30, 90, 150, 210, 270, 330)] + [('windows', '#1b1d21'),
                 ('term', 0, dict(leads=['M-40 -309L-43 -286', 'M40 -309L43 -286'], board=(94, -360, -307, '#303236'), rivet=(0, -318, 9, 6), marks=(34, -327, '#9a9c9f'),
                                  arm=(36, 36, 9, 38, -352), tab=(31, 19, 36, -347))),
                 ('disc', 276, '#1d1e21'), ('disc', 266, '#c3c6c4')])
    W['dv77'] = win(dict(p=(294, 397, 19.5, 18, 22), at=SIX, lip=(5, '#43474e')))

    # --- Warehouse Reaper HP (gloss black, the cone reads lighter than the frame)
    H['reaper'] = [('outline', '#26272a'), ('disc', 424, '#0c0d0e', 'thin soft'), ('disc', 400, '#191a1c', 'thin soft'), ('disc', 300, '#222326', 'thin soft'),
                   ('holes', 8, 443, 7.5, 0, '#8f8d86'), ('windows', '#2c2d30'),
                   ('term', 0, dict(board=(114, -313, -258, '#cdd1d0'), marks=(36, -299), arm=(48, 36, 8, 0, -308), tab=(40, 16, 15, -312))),
                   ('disc', 267, '#c5c9c6')]
    W['reaper'] = win(dict(p=(262, 372, 31, 30, 24), at=FOUR, lip=(5, '#3b3c41')))

    # --- Hesu Demon
    H['hesu'] = [('outline', '#37383b'), ('disc', 424, '#18191b', 'thin soft'), ('disc', 408, '#28292c', 'thin soft'), ('holes', 4, 443, 7, 45, '#9b9a94'), ('windows', '#18191b'),
                 ('term', 0, dict(leads=['M-28 -323L-31 -302', 'M28 -323L31 -302'], board=(96, -342, -322, '#e6e6e2'), screw=(0, -332, 7),
                                  arm=(42, 32, 13, 0, -333), tab=(32, 17, 33, -338), solder=(32, -331, 8))),
                 ('disc', 300, '#3a3b3f', 'thin soft'), ('disc', 284, '#2a2b2e', 'thin soft')]
    W['hesu'] = win(dict(p=(312, 372, 28, 28, 18), at=FOUR, lip=(5, '#3e3f43')))

    # --- Fane LCFR-150 (matte gasket rim with small mounting tabs, gloss pressed basket)
    H['lcfr'] = [('outline', '#3a3b3d'), ('disc', 425, '#131415'), ('holes', 8, 442.5, 5.5, 0, '#a09f99'), ('windows', '#2b2c2f')]
    H['lcfr'] += [('dot', a, sx * 25, -268, 2.8, '#6b6b68', 'ns') for a in (90, 270) for sx in (-1, 1)]
    H['lcfr'] += [('term', 180, dict(board=(100, -313, -260, '#5b5d60'), eyelets=[(30, -277, 8)], marks=(13, -297, '#c3c5c7'),
                                     arm=(41, 38, 9, 0, -319), tab=(35, 13, 30, -313), solder=(35, -302, 6.5))),
                  ('line', 256), ('disc', 236, '#222324')]
    W['lcfr'] = win(dict(p=(262, 380, 34, 36, 26), at=FOUR))

    # --- Peavey Blue Marvel
    BF = '#2b2c2f'
    H['bluemarvel'] = [('outline', '#3b3d42'), ('disc', 426, '#1c1d20', 'thin soft'), ('disc', 404, BF, 'thin soft'), ('holes', 8, 444, 7, 0, '#9b9a94'), ('windows', '#1b1c1f')]
    H['bluemarvel'] += [('rect', a, 318, 50, 30, '#1b1c1f', 4) for a in (45, 135, 225, 315)]
    H['bluemarvel'] += [('term', 90, dict(leads=['M-38 -275L-41 -258', 'M38 -275L41 -258'], board=(95, -322, -273, '#1d1e20'), rivet=(0, -285, 8, 6), marks=(34, -297, '#8a8c8f'),
                                          arm=(35, 34, 9, 40, -318), tab=(30, 18, 34, -316))),
                        ('disc', 262, '#17181a'), ('disc', 247, '#2a2b2f', 'thin soft'), ('disc', 228, '#b7bcc0')]
    W['bluemarvel'] = win(dict(p=(287, 350, 27, 25, 18), at=[0, 180], lip=(5, '#3f4146')), dict(p=(268, 369, 30, 29, 22), at=[90, 270], lip=(5, '#3f4146')))

    # --- Jensen CH 12/35 (ribbed vintage-style basket with concentric slots)
    CF, RIB = '#40595f', '#4d6a70'
    five = [60, 120, 180, 240, 300]
    H['c1235'] = [('outline', CF), ('line', 432), ('holes', 8, 452, 5.5, 0, '#a9aaa4'), ('windows', '#2a2b2f')]
    H['c1235'] += [('rect', a, 335, 14, 190, RIB, 7) for a in (30, 90, 150, 210, 270, 330)]
    H['c1235'] += [('term', 0, jterm(-270)), ('disc', 240, CF), ('line', 200), ('disc', 150, '#34494e'), ('disc', 140, '#b9bdb8')]
    W['c1235'] = win(dict(p=(350, 405, 21, 21, 26), at=five), dict(p=(296, 336, 21, 21, 19), at=five), dict(p=(250, 280, 19, 19, 14), at=five),
                     dict(p=(342, 392, 21, 21, 24), at=[0]), dict(p=(264, 312, 22, 22, 22), at=[0]))

    # --- Peavey Sheffield (chrome): six windows with a rolled lip
    H['sheffield'] = [('outline', '#d4d8da'), ('disc', 430, '#b9bec2'), ('line', 405), ('holes', 8, 445, 7, 0, '#55575a'), ('windows', '#1b1c1f'),
                      ('term', 0, dict(leads=['M-30 -330C-52 -322 -58 -306 -58 -290', 'M30 -330C52 -322 58 -306 58 -290'], board=(50, -360, -307, '#1f2022'), bar=(94, -342, -327, '#1f2022'),
                                        rivet=(0, -318, 8, 7), pinhole=(0, -349, 3), arm=(36, 38, 11, 0, -352), tab=(33, 18, 30, -357))),
                      ('disc', 283, '#8b9196'), ('disc', 271, '#2c2d30')]
    W['sheffield'] = win(dict(p=(298, 395, 16.2, 19.6, 14), sag=3, at=[0, 60, 120, 180, 240, 300], lip=(9, '#e6e9ea')))      # terminals at 12 o'clock

    for k in CFG:
        CFG[k]['h'] = H[k]
        CFG[k]['win'] = W.get(k, {})
        CFG[k].pop('outline', None)

    # purpleback re-squared on its four corner holes
    CFG['pb'].update(sil=('fixed', 688.5, 501.0, 316), frame_rot=-2.55)
    L('pb', c=(487.0, 508.5))

    # ---- labels (second round)
    L('lcfr', base=[(1.0, '#151516')], zones=[], no_layers=True)
    L('dv77', base=[(1.035, '#151516')], zones=[], no_layers=True)
    for i, op in enumerate(CFG['dv77']['h']):
        if op[:2] == ('disc', 276):
            CFG['dv77']['h'][i] = ('disc', 277, '#8f9193')
        if op[:2] == ('disc', 266):
            CFG['dv77']['h'][i] = ('line', 270)
    L('reaper', c=(494.6, 493.8), r=250.0, fit=False, base=[(1.0, '#d0453a')], zones=[], no_layers=True)
    L('silverbird', base=[(1.025, '#d2d2c6'), (0.877, '#c9cac8', 1)], zones=[], no_layers=True)
    L('tornado', base=[(1.0, '#e9e8e1')], zones=[], no_layers=True)
    L('tornado', rot=-1.4)
    L('c1235', c=(489.7, 508.3), r=136.0, fit=False)
    L('c1235', base=[(1.0, '#e8e1d5')], zones=[], no_layers=True)
    CFG['c1235']['h'] = [('disc', 153, '#34494e') if op[:2] == ('disc', 150) else ('disc', 144, '#b9bdb8') if op[:2] == ('disc', 140) else op for op in CFG['c1235']['h']]
    L('hesu', c=(486.3, 481.3), r=253.0, fit=False, base=[(1.095, '#cfd3cf'), (1.0, '#2a2524', 1)], zones=[], no_layers=True)
    L('bluemarvel', zones=[], no_layers=True, grad=[(0, '#0b0e13'), (0.45, '#0e1d30'), (0.72, '#144a80'), (1, '#2580c8')])
    L('sheffield', base=[(1.0, '#dfe0d8'), (0.905, '#d3d4d5', 1)], zones=[], no_layers=True)
    L('silverbird', base=[(1.025, 'grad'), (0.877, '#c9cac8', 1)], grad=[(0, '#f1f1ea'), (0.35, '#d0d0c8'), (0.6, '#e4e4dc'), (1, '#b4b4ac')])

    # Blue Marvel: drawn with the terminals at the top (the whole frame is turned a quarter turn; the label stays level)
    def turn(op):
        if op[0] in ('rect', 'term', 'dot'):
            return (op[0], (op[1] - 90) % 360) + tuple(op[2:])
        return op
    CFG['bluemarvel']['h'] = [turn(op) for op in CFG['bluemarvel']['h']]
    for sh in CFG['bluemarvel']['win']['shapes']:
        sh['at'] = [(a - 90) % 360 for a in sh['at']]
