"""MakeHuman (CC0) base body -> Blender mesh + armature. Reads the data files only."""
import json, gzip, os
# the data folder of github.com/makehumancommunity/mpfb2 (its assets are CC0). Only needed to rebuild figure.blend.
import numpy as np
D = os.environ.get('MPFB_DATA', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mpfb2', 'src', 'mpfb', 'data'))

def load_obj():
    V, F, G, g = [], [], [], None
    for l in open(f'{D}/3dobjs/base.obj'):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('g '): g = l.split()[1]
        elif l.startswith('f '): F.append([int(t.split('/')[0]) - 1 for t in l.split()[1:]]); G.append(g)
    return np.array(V, float), F, G

def target(V, path, w):
    p = f'{D}/targets/{path}.target.gz'
    n = 0
    for l in gzip.open(p, 'rt'):
        if not l.strip() or l[0] in '#"': continue
        a = l.split()
        if len(a) < 4: continue
        V[int(a[0])] += w * np.array([float(a[1]), float(a[2]), float(a[3])]); n += 1
    return n

def to_blender(V):
    return np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1) * 0.1

def athlete(V, muscle=0.92, weight=0.0, ideal=0.8, extra=()):
    """gender male, age young; muscle 0.5..1 between average and max; weight -1..1"""
    m = {'averagemuscle': 1 - (muscle - .5) * 2, 'maxmuscle': (muscle - .5) * 2}
    w = {'averageweight': 1 - abs(weight), 'maxweight' if weight > 0 else 'minweight': abs(weight)}
    for r in ('african', 'asian', 'caucasian'): target(V, f'macrodetails/{r}-male-young', 1 / 3)
    for mk, mv in m.items():
        for wk, wv in w.items():
            if mv * wv > 0:
                target(V, f'macrodetails/universal-male-young-{mk}-{wk}', mv * wv)
                target(V, f'macrodetails/proportions/male-young-{mk}-{wk}-idealproportions', mv * wv * ideal)
    for t, a in extra: target(V, t, a)
    return V
