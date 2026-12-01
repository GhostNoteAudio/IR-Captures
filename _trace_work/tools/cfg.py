"""Per-speaker configuration. Coordinates for 'sil' circle guesses are third-scale px of the upright photo."""
P = 'PXL_20251020_'
CFG = {
    'v30':   dict(src=P + '133115400.jpg', rot=180, sil=('fixed', 686, 521, 438), hole_rf=0.975, holes=4, hole_a0=45),
    'f25':   dict(src=P + '133631111.jpg', rot=180, sil=('circle', 669, 523, 446), hole_rf=0.965, holes=4, hole_a0=45),
    'pb':    dict(src='PXL_20251022_111542811.jpg', rot=0, sil=('fixed', 689.5, 501.4, 316), frame_rot=-2.1, holes=4, hole_a0=45, gamma=2.0),
    'silverbird': dict(src=P + '133146199.jpg', rot=180, sil=('dark', 110), hole_rf=0.985, holes=8),
    'tornado':    dict(src=P + '133206526.jpg', rot=180, sil=('dark', 110), hole_rf=0.973, holes=8),
    'dv77':  dict(src=P + '133228636.jpg', rot=180, sil=('dark', 110), hole_rf=0.957, hole_scan=0.015, hole_search=5, holes=8),
    'reaper': dict(src=P + '133336328.jpg', rot=270, sil=('dark', 100), hole_rf=0.965, holes=8),
    'hesu':  dict(src=P + '133426375.jpg', rot=180, sil=('dark', 110), hole_rf=0.98, holes=4, hole_a0=45),
    'lcfr':  dict(src=P + '133455918.jpg', rot=180, sil=('fixed', 672.7, 517.8, 413), hole_rf=0.973, hole_scan=0.012, hole_search=6, holes=8),
    'bluemarvel': dict(src=P + '133551207.jpg', rot=180, sil=('dark', 145), hole_rf=0.96, hole_scan=0.02, hole_search=6, holes=8),
    'c1235': dict(frame_rot=-0.2, src=P + '133613569.jpg', rot=180, sil=('dark', 110), hole_rf=0.97, holes=8),
    'g12k':  dict(src=P + '133651704.jpg', rot=180, sil=('circle', 691, 498, 419), hole_rf=0.965, holes=4, hole_a0=45),
    'sheffield': dict(src=P + '133715054.jpg', rot=180, sil=('circle', 684, 514, 426), hole_rf=0.95, holes=8),
}

LAB = {'v30': ((490, 494), 245), 'f25': ((492, 481), 225), 'pb': ((490, 496), 222), 'lcfr': ((500, 487), 210), 'bluemarvel': ((486, 494), 245), 'silverbird': ((490, 491), 236), 'tornado': ((494, 486), 171), 'dv77': ((501, 486), 258), 'reaper': ((490, 494), 253), 'hesu': ((490, 481), 278), 'c1235': ((496, 484), 150), 'g12k': ((496, 486), 256), 'sheffield': ((499, 486), 257)}
for _k, (_c, _r) in LAB.items():
    CFG[_k].setdefault('label', {}).update(c=_c, r=_r)

# refined label circles (normalised frame px) and analysis zones
def L(key, **kw):
    CFG[key]['label'].update(kw)

L('v30', special='v30', gold='#d8b978')
L('f25', c=(494, 498), r=225, tol=0.02,
  zones=[dict(r=(0, 0.945), k=2, map=['paper', 'ink'], bg='paper', fills=dict(ink='#8a3640'), min_area=6, eps=0.4)])
L('pb', c=(485.7, 508.2), r=222.7, tol=0.02,
  zones=[dict(r=(0.345, 0.985), k=2, map=['purple', 'white'], bg='purple', fills=dict(white='#f5f3ee'), min_area=6, eps=0.4)])
L('lcfr', zones=[dict(r=(0, 0.985), k=5, map=['bg', 'white', 'gold', 'bg', 'bg'], bg='bg', fills=dict(white='#f1ede2', gold='#e8d283'), min_area=10)])
L('bluemarvel', c=(487, 494), r=216, tol=0.03,
  zones=[dict(r=(0, 0.985), k=6, map=['bg', 'white', 'blue', 'bg', 'white', 'navy'], bg='bg', order=['navy', 'blue', 'white'],
              fills=dict(navy='#1b4f80', blue='#2f93d8', white='#f3f6f6'), min_area=20)])
L('silverbird', zones=[
    dict(r=(0, 0.682), k=5, map=['light', 'dark', 'white', 'body', 'bg'], bg='bg', order=['light', 'body', 'dark', 'white'],
         fills=dict(light='#a3a39f', body='#7e7e7c', dark='#55555a', white='#f3f2ed'), min_area=12),
    dict(r=(0.69, 0.985), seeds=[(222, 218, 191), (188, 184, 162), (100, 100, 98)], map=['g', 'g', 'ink'], bg='g', fills=dict(ink='#5a5a58'), pre=1.6, blur=1.2, min_area=14)])
L('tornado', zones=[
    dict(r=(0, 0.772), k=5, map=['mid', 'white', 'navy', 'bg', 'stripe'], bg='bg', order=['mid', 'stripe', 'navy', 'white'],
         fills=dict(mid='#5b6fb5', stripe='#35469b', navy='#262b57', white='#f6f6f4'), min_area=12),
    dict(r=(0.78, 0.985), k=2, map=['ring', 'ink'], bg='ring', fills=dict(ink='#4a4d57'), min_area=10)])
L('dv77', c=(494, 491.5), r=254, tol=0.02,
  zones=[dict(r=(0, 0.985), k=3, map=['bg', 'ink', 'bg'], bg='bg', fills=dict(ink='#ecebe6'), min_area=8, fat=6)])
L('reaper', c=(497, 503), r=245, tol=0.02,
  zones=[dict(r=(0, 0.985), k=7, map=['red', 'dark', 'cream', 'dark', 'cream', 'ochre', 'cream'], bg='cream', order=['red', 'ochre', 'dark'],
              fills=dict(red='#cf4336', ochre='#b98d4f', dark='#23222b'), min_area=10, eps=0.5)])
L('hesu', tol=0.02, zones=[dict(r=(0, 0.94), k=3, map=['beige', 'beige', 'dark'], bg='dark', fills=dict(beige='#e3d3c0'), min_area=8, eps=0.5)])
L('c1235', r=127, tol=0.03, zones=[dict(r=(0, 0.97), k=4, map=['blue', 'dark', 'paper', 'dark'], bg='paper', order=['blue', 'dark'], fills=dict(blue='#3a9fe6', dark='#1f232b'), min_area=8)])
L('g12k', tol=0.02, zones=[dict(r=(0.23, 0.975), k=3, map=['bg', 'black', 'bg'], bg='bg', fills=dict(black='#1b1b1d'), min_area=8)])
L('sheffield', r=260, tol=0.02, zones=[dict(r=(0, 0.94), k=4, map=['mid', 'bg', 'black', 'bg'], bg='bg', order=['mid', 'black'], fills=dict(mid='#707175', black='#161617'), min_area=14)])

import cfg_h
cfg_h.apply(CFG, L)

import cfg_fix
cfg_fix.apply(CFG, L)

import cfg_fix2
cfg_fix2.apply(CFG, L)

import cfg_fix3
cfg_fix3.apply(CFG, L)

import cfg_h2
cfg_h2.apply(CFG, L)

import cfg_karnivore
cfg_karnivore.apply(CFG)
