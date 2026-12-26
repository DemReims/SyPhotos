"""Doublons, photos ratées, objets et vieux scans. Ces listes sont des propositions : rien n'est jamais supprimé ici."""
import collections as C, datetime as D, json, os, re
import base as B

COPIE, SERIE, ECART = .985, .93, 10   # ressemblances mesurées sur la signature 32 x 32 ; secondes entre deux photos d'une même série
SEUIL, MAX, PRES = .085, 6, .035
PLUS = {'poupée': .105, 'photo floue': .1, 'balançoire': .1, 'baptême': .1}   # mots proposés trop souvent à tort


def moment(i):
    if i[2] and not i[1].endswith('T12:00:00') and not i[1].startswith('0000'):
        try:
            return D.datetime.fromisoformat(i[1]).timestamp()
        except ValueError:
            pass


def jumelle(v, a, b):
    """Même image : presque identique au pixel, et même instant, date inconnue ou dates très éloignées (renvoi)."""
    if v < .995:
        return False
    d = None if a is None or b is None else abs(a - b)
    return d is None or d <= 1 or d > 86400 or d % 3600 <= 1


def doublons(A):
    import numpy as np
    R = [(i, v) for i in B.lit('index.json')['items'] for v in [A.J['image'].v(i[4])] if v and v[0] >= 0]
    if len(R) < 2:
        return B.ecrit('dups.json', dict(groups=[]))
    G = A.vec('signatures', 1024)
    brut = np.asarray(np.memmap(G.p, np.float16, 'r', shape=(G.n, 1024))[[v[0] for _, v in R]], np.float32)
    ec = brut.std(1)
    brut -= brut.mean(1, keepdims=True)
    brut /= np.maximum(np.linalg.norm(brut, axis=1, keepdims=True), 1e-6)
    ar, co = np.array([v[1] for _, v in R]), np.array([v[2] for _, v in R], np.float32)
    T = [moment(i) for i, _ in R]
    t = np.array([-1e12 - 1e3 * n if x is None else x for n, x in enumerate(T)])
    N, P = C.defaultdict(dict), 3000
    for a in range(0, len(R), P):
        for b in range(a, len(R), P):
            s = brut[a:a + P] @ brut[b:b + P].T
            i, j = np.nonzero(s >= SERIE)
            v = s[i, j]
            i, j = i + a, j + b
            m = (i < j) & (ec[i] > 12) & (ec[j] > 12) & (np.abs(np.log(ar[i] / ar[j])) < .04) & (np.abs(co[i] - co[j]).max(1) < 14) & ((v >= COPIE) | (np.abs(t[i] - t[j]) <= ECART))
            for x, y, z in zip(i[m].tolist(), j[m].tolist(), v[m].tolist()):
                N[x][y] = N[y][x] = z
    pris, out = set(), []
    for i in sorted(N, key=lambda i: (-len(N[i]), i)):
        g = [] if i in pris else [i] + [j for j in sorted(N[i], key=lambda j: -N[i][j]) if j not in pris]
        if len(g) > 1:
            pris.update(g)
            genre = 'copie' if all(jumelle(N[i][j], T[i], T[j]) for j in g[1:]) else 'serie'
            out.append([genre, [R[x][0][4] for x in sorted(g, key=lambda x: (-R[x][0][3], R[x][0][0]))]])
    B.ecrit('dups.json', dict(groups=sorted(out)))


def ratees(A):
    import numpy as np
    R = {i[4]: v[3] for i in B.lit('index.json')['items'] for v in [A.J['image'].v(i[4])] if v and v[3] and not re.search(r'(?i)capture|screenshot|scan', i[0])}
    ok = [m[3] for m in R.values() if m[1] >= 45 and m[2] >= 9]
    s = min(60., float(np.percentile(ok, 1.2))) if len(ok) > 2000 else 20.
    g = lambda m: 0 if m[1] < 45 else 1 if m[2] < 9 else 2 if m[3] < s else None
    B.ecrit('ratees.json', dict(f={k: [g(m), m[3]] for k, m in R.items() if g(m) is not None}, seuil=round(s, 1), fait=len(R), total=len(R)))


def scans(A):
    """Scans sans date sûre, réunis par pellicule probable : fichiers qui se suivent et images qui se ressemblent."""
    import numpy as np
    I = [i for i in B.lit('index.json')['items'] if re.search(r'(?i)scan|numéris|diapo|négatif|negatif|argenti', i[0]) and not i[2] and B.est_image(i[0])]
    I = [(i, A.J['objets'].v(i[4])) for i in sorted(I, key=lambda i: [(1, int(x), '') if x.isdigit() else (0, 0, x) for x in re.split(r'(\d+)', i[0])])]
    I = [(i, l) for i, l in I if l is not None]
    X, G, c = A.vec('objets', 768).lit([l for _, l in I]), [], None
    for (i, _), a in zip(I, X):
        s = float(a @ c) if c is not None else 0
        if G and len(G[-1]) < 12 and os.path.dirname(i[0]) == os.path.dirname(G[-1][-1][0]) and (s > .72 or len(G[-1]) < 3 and s > .6):
            G[-1].append(i)
            c = c * .6 + a * .4
            c /= np.linalg.norm(c)
        else:
            G.append([i])
            c = a
    B.ecrit('scans.json', dict(g=[[i[4] for i in g] for g in G]))


def objets(A, total):
    """Compare l'empreinte de chaque photo à celle des mots."""
    import numpy as np, modeles, mots, vision
    t = [f for _, L in mots.R for f, _ in L]
    r = [[n, len(L)] for n, L in mots.R]
    E = np.load(B.ICI + '/mots.npy').astype(np.float32)
    n0 = len(t)
    perso = [m for m in (B.corrections().get('mots') or {}) if m not in t]
    if perso and modeles.pret('mots'):
        c = B.lit('ia/mots-perso.json', {})
        neufs = [m for m in perso if m not in c]
        if neufs:
            for m, v in zip(neufs, vision.textes(['une photo de ' + m for m in neufs])):
                c[m] = [round(float(z), 5) for z in v]
            B.ecrit('ia/mots-perso.json', c)
            vision.libere()
        E = np.concatenate([E, np.array([c[m] for m in perso], np.float32)])
        t += perso
        r.append(['Mes mots', len(perso)])
    s0 = np.array([PLUS.get(m, SEUIL) for m in t], np.float32)
    ix = {i[4] for i in B.lit('index.json')['items']}
    L = [(k, v) for k, (_, v) in A.J['objets'].d.items() if v is not None and k in ix]
    f = {}
    for a in range(0, len(L), 4000):
        S = A.vec('objets', 768).lit([v for _, v in L[a:a + 4000]]) @ E.T
        for (k, _), v in zip(L[a:a + 4000], S):
            o = [int(j) for j in np.argsort(-v[:n0])[:MAX] if v[j] >= s0[j] and v[j] >= v[:n0].max() - PRES] + [j for j in range(n0, len(t)) if v[j] >= SEUIL]
            if o:
                f[k] = o
    B.ecrit('objets.json', dict(t=t, r=r, f=f, fait=len(L), total=total))
