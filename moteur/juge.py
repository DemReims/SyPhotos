"""Juge personnel des photos signalées : apprend des réponses données sur ce NAS (« Pas intime » ou « Privée ») pour ne plus arrêter les mêmes fausses alertes.
   Il est livré vide. Sous 60 photos gardées privées, la règle habituelle s'applique seule. Il compare chaque photo signalée à celles déjà jugées, d'après l'empreinte calculée pour la recherche d'objets
   et les deux notes du contrôle. Aucune image ni aucun nom de fichier n'est gardé : ia/juge.npz ne contient que des nombres. Une photo très suspecte reste toujours à vérifier, quoi qu'il en pense."""
import os
import base as B

GAMMA, LISSE, POIDS, MARGE = 2., 1., .1, .01
RAPPEL = dict(high=1., mid=.99, low=.97)   # part des photos privées connues qui doivent rester signalées, selon le niveau de prudence
MINI, PAS, TOURS = 60, 25, 8   # photos privées avant de commencer ; réponses nouvelles avant de réapprendre, une fois en service ; journées réparties pour l'essai
MAXI = 2000, 3000   # photos privées et autres gardées pour l'apprentissage : au-delà, le calcul serait trop long sur un NAS


def lo(p):
    import numpy as np
    p = np.clip(np.asarray(p, float), 1e-3, .999)
    return np.log(p / (1 - p))


def notes(v):
    return [lo(max(v[0], 0)), lo(v[1])]


def certaine(v, controle):
    """Très suspecte : toujours à vérifier. Sans contrôle du corps, la note de l'image suffit."""
    return v[0] >= .9 and (v[1] >= .6 or 'nudenet' not in controle) or v[1] >= .6 and 'image' not in controle


def noyau(X, Y):
    import numpy as np
    return np.exp(-GAMMA * np.maximum((X ** 2).sum(1)[:, None] + (Y ** 2).sum(1) - 2 * X @ Y.T, 0))


def ajuste(X, y):
    """Régression à noyau ; les photos privées, plus rares, pèsent autant que les autres."""
    import numpy as np
    return np.linalg.solve(noyau(X, X) + LISSE * np.diag(np.where(y > 0, 2 * y.mean(), 2 * (1 - y.mean()))), y * 2 - 1)


def applique(X, Y, c):
    import numpy as np
    return np.concatenate([np.clip((noyau(X[a:a + 500], Y) @ c + 1) / 2, 0, 1) for a in range(0, len(X), 500)]) if len(X) else np.zeros(0)


def controle_de(A, k):
    return A.J['intime'].d[k][0].rpartition('|')[2] if k in A.J['intime'].d else ''


def jugees(A, co, controle):
    """[(clé, note, numéro d'empreinte, privée ?)] des photos déjà jugées, avec le même contrôle qu'aujourd'hui."""
    L = []
    for k, r in sorted((co.get('reviews') or {}).items()):
        v, e = A.J['intime'].v(k), A.J['objets'].v(k)
        if r in ('ok', 'private') and B.est_image(k) and v and e is not None and controle_de(A, k) == controle:
            L.append((k, v, e, r == 'private'))
    for prive, n in zip((True, False), MAXI):
        M = [x for x in L if x[3] == prive]
        if len(M) > n:
            garde = {M[i * len(M) // n][0] for i in range(n)}
            L = [x for x in L if x[3] != prive or x[0] in garde]
    return L


def essai(X, y, jours):
    """Note de chaque photo par un juge qui n'a vu aucune photo de la même journée."""
    import numpy as np
    U = sorted(set(jours), key=lambda j: (-sum(y[i] for i, d in enumerate(jours) if d == j), j))
    tour = {j: n % TOURS for n, j in enumerate(U)}
    G, o = np.array([tour[j] for j in jours]), np.zeros(len(y))
    for t in range(TOURS):
        m = G == t
        if m.any() and 0 < y[~m].sum() < (~m).sum():
            o[m] = applique(X[m], X[~m], ajuste(X[~m], y[~m]))
    return o   # 0 quand l'essai est impossible : le seuil tombe alors à zéro et rien n'est écarté


def apprend(A, co, controle):
    """Réapprend quand assez de réponses ont changé. Renvoie True si le juge a changé."""
    import numpy as np
    import analyse
    rv = co.get('reviews') or {}
    et, n = B.lit('ia/juge-etat.json', {}), len(rv)
    if not controle or et.get('controle') == controle and abs(n - et.get('reponses', -PAS)) < (PAS if et.get('actif') else 1):
        return False
    L, f = jugees(A, co, controle), B.data() + '/ia/juge.npz'
    y = np.array([float(x[3]) for x in L])
    et = dict(reponses=n, controle=controle, photos=len(L), privees=int(y.sum()), maj=B.maintenant(), actif=0)
    if y.sum() < MINI or y.sum() == len(y):
        vieux = os.path.exists(f)
        if vieux:
            os.unlink(f)
        B.ecrit('ia/juge-etat.json', et)
        return vieux
    dates = {i[4]: i[1][:10] for i in B.lit('index.json', dict(items=[]))['items']}
    dates.update({i[0]: i[4][:10] for i in B.lit('private.json', dict(items=[]))['items']})
    S = np.array([notes(x[1]) for x in L])
    ec = S.std(0)
    ps = np.where(ec > 1e-3, POIDS / np.maximum(ec, 1e-3), 0)
    X = np.hstack([A.vec('objets', 768).lit([x[2] for x in L]).astype(np.float64), S * ps])
    o = essai(X, y, [dates.get(x[0], '') for x in L])
    P = np.sort(o[y > 0])
    T = {k: float(P[int((1 - v) * len(P) + 1e-9)]) - (MARGE if v == 1 else 0) for k, v in RAPPEL.items()}
    r = {}
    for k, s in T.items():   # mesure sur ses propres réponses, montrée dans les réglages
        a, m = analyse.LV[k]
        av = np.array([x[1][0] >= a or x[1][1] >= m for x in L])
        ap = av & ((o >= s) | np.array([certaine(x[1], controle) for x in L]))
        r[k] = dict(avant=int(av.sum()), apres=int(ap.sum()), privees=int((av & (y > 0)).sum()), privees_apres=int((ap & (y > 0)).sum()))
    m = os.umask(0o077)
    np.savez(f[:-4] + '-tmp.npz', X=X.astype(np.float32), c=ajuste(X, y), ps=ps, **{'s_' + k: np.array(v) for k, v in T.items()})
    os.replace(f[:-4] + '-tmp.npz', f)
    os.umask(m)
    B.ecrit('ia/juge-etat.json', dict(et, actif=1, essai=r))
    B.dit('juge personnel : appris sur', len(L), 'photos')
    return True


class Avis:
    """Le juge prêt à servir. Notes gardées en mémoire le temps d'un passage."""

    def __init__(s, A, level):
        import numpy as np
        s.A, s.n = A, {}
        s.controle = B.lit('ia/juge-etat.json', {}).get('controle', '')
        with np.load(B.data() + '/ia/juge.npz') as z:
            s.X, s.c, s.ps = z['X'].astype(np.float64), z['c'], z['ps']
            s.seuil = float(z['s_' + (level if level in RAPPEL else 'high')])

    def connait(s, k):
        return B.est_image(k) and s.A.J['objets'].v(k) is not None and bool(s.A.J['intime'].v(k)) and controle_de(s.A, k) == s.controle

    def charge(s, K):
        import numpy as np
        K = [k for k in K if k not in s.n and s.connait(k)]
        if K:
            E = s.A.vec('objets', 768).lit([s.A.J['objets'].v(k) for k in K]).astype(np.float64)
            N = np.array([notes(s.A.J['intime'].v(k)) for k in K]) * s.ps
            s.n.update(zip(K, applique(np.hstack([E, N]), s.X, s.c).tolist()))

    def note(s, k):
        s.charge([k])
        return s.n.get(k)

    def blanchit(s, k):
        """Signalée par la règle habituelle, mais reconnue comme une fausse alerte."""
        n = s.note(k)
        return n is not None and n < s.seuil and not certaine(s.A.J['intime'].v(k), s.controle)

    def soupconne(s, k):
        """Juste sous la règle habituelle, mais ressemblante aux photos gardées privées."""
        v, n = s.A.J['intime'].v(k), s.note(k)
        return n is not None and s.seuil > 0 and (v[0] >= .1 or v[1] >= .12) and n >= s.seuil


def avis(A, r):
    if not r['iaJuge'] or not os.path.exists(B.data() + '/ia/juge.npz'):
        return None
    try:
        return Avis(A, r['level'])
    except Exception as e:   # fichier abîmé : la règle habituelle suffit
        B.dit('juge personnel indisponible :', type(e).__name__)
        return None
