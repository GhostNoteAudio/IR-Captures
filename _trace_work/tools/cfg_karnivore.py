"""Eminence Karnivore (Kristian Kohle signature). Added 2026-11-30 from a rear-view product image the user supplied (ref/karnivore.webp),
prepared by karnivore_prep.py instead of the photo pipeline in spk.py. Imported last by cfg.py.

Units as cfg_h2: rim radius 460, angles clockwise from 12 o'clock. The image shows no terminals, so the terminal strip is the one
drawn for the other Eminence in the pack (DV-77), placed at 12 o'clock."""


def apply(CFG):
    SIX = [0, 60, 120, 180, 240, 300]
    FLANGE, STEP, BOWL, RIB, LIP, HUB = '#b22a31', '#7a171d', '#a9262d', '#c5474a', '#cf5f5f', '#9b2228'
    h = ([('outline', FLANGE), ('disc', 428, STEP, 'thin soft'), ('disc', 414, BOWL, 'thin soft'), ('holes', 8, 444, 7.5, 0, '#a5a39c')]
         + [('rect', a, 356, 20, 124, RIB, 10, 'thin soft') for a in (30, 90, 150, 210, 270, 330)]
         + [('windows', '#161617'),
            ('term', 0, dict(leads=['M-40 -309L-43 -286', 'M40 -309L43 -286'], board=(94, -360, -307, '#303236'), rivet=(0, -318, 9, 6), marks=(34, -327, '#9a9c9f'),
                             arm=(36, 36, 9, 38, -352), tab=(31, 19, 36, -347))),
            ('disc', 282, HUB, 'thin soft')])
    CFG['karnivore'] = dict(
        src=None, file='speaker-eminence-karnivore', title='Eminence Karnivore',
        h=h, win=dict(shapes=[dict(p=(296, 392, 17.5, 20.5, 24), sag=9, at=SIX, lip=(5, LIP))]),
        label=dict(c=(500, 500), r=240, draw_r=240, zones=[], no_layers=True, base=[(1.0, '#262527'), (0.95, '#0e0e0f', 1)]))
