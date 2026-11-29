"""Fourth-pass corrections. Imported at the end of cfg.py."""


def apply(CFG, L):
    # Blue Marvel: "BLUE" is a bright outline over a darker blue letter fill
    L('bluemarvel', zones=[
        dict(r=(0, 0.985), k=6, map=['bg', 'white', 'bg', 'bg', 'bg', 'bg'], bg='bg', fills=dict(white='#f3f6f6'), min_area=14, fat=4.0),
        dict(r=(0, 0.985), box=(-0.66, -0.40, 0.56, -0.02), k=6, map=['bg', 'bg', 'blue', 'bg', 'navy', 'blue'], bg='bg', order=['navy', 'blue'],
             fills=dict(navy='#17456f', blue='#3aa6e8'), min_area=30, fat=0.0)])
    # Silverbird: ring text sits on glitter foil, so smooth harder before the adaptive threshold
    z = CFG['silverbird']['label']['zones']
    z[1] = dict(r=(0.70, 0.975), kind='adapt', fill='#5a5a58', pre=2.8, block=22, min_range=62, min_area=55, eps=0.5)
    # LCFR-150: small mounting tabs break the round rim at each hole
    CFG['lcfr'].pop('outline', None)
    CFG['lcfr']['h'] = [('ears', 8, 0, 455, 14, '#3a3b3d')] + CFG['lcfr']['h']
