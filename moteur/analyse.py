"""Analyse photo par photo : visages, photos intimes, animaux, objets, doublons, photos ratées. Reprise après une coupure, une photo au plus est perdue."""
import hashlib, os, struct, time
import base as B, modeles as M

LV = dict(high=(.15, .2), mid=(.3, .32), low=(.5, .45))   # (image entière, corps) : au-dessus, la photo est à vérifier


def quoi(cf, r):
    """{partie: version du modèle}. Changer de modèle refait seulement la partie concernée."""
    L = M.voulus(cf, r)
    Q = {}
    if 'insightface' in L or 'yunet' in L:
        v = 'insightface' if 'insightface' in L else 'yunet'
        if M.pret(v):
            Q['visages'] = f"{v}-{r['iaTaille']}-{r['iaPasses']}"
    n = [m for m in ('image', 'nudenet') if m in L and M.pret(m)]
    if n:
        Q['intime'] = '+'.join(n)
    for m in ('animaux', 'objets'):
        if m in L and M.pret(m):
            Q[m] = '1'
    if cf['analyse'] and (r['iaDoublons'] or r['iaRatees']):
        Q['image'] = '1'   # signature de doublon, netteté et teintes : ne demande aucun modèle
    return Q


def mesure(im):
    """[moyenne, clair, écart, netteté de la zone la plus nette] : un portrait à fond flou a une zone nette, une photo bougée n'en a pas."""
    import cv2, numpy as np
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    k = 320 / max(g.shape)
    g = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else g
    l = cv2.Laplacian(g, cv2.CV_32F)
    h, w = g.shape
    Z = sorted(float(l[y * h // 4:(y + 1) * h // 4, x * w // 4:(x + 1) * w // 4].var()) for y in range(4) for x in range(4)) if min(h, w) >= 8 else [0, 0]
    return [round(float(g.mean()), 1), round(float(np.percentile(g, 98)), 1), round(float(g.std()), 1), round(Z[-2], 1)]


def teinte(k, im):
    """13 octets lus par l'app avant l'arrivée de la photo : clé, 4 couleurs, proportions."""
    import cv2
    h, w = im.shape[:2]
    q = cv2.resize(im, (2, 2), interpolation=cv2.INTER_AREA).reshape(4, 3).tolist()
    return struct.pack('<I4HB', B.fnv(k), *((r >> 3) << 11 | (g >> 2) << 5 | b >> 3 for b, g, r in q), min(255, max(1, round(40 * w / h)))).hex()


class Analyse:
    PARTIES = ('visages', 'intime', 'animaux', 'objets', 'image')

    def __init__(s, seul=False):
        s.J = {p: B.Journal(p, seul) for p in s.PARTIES}
        s.V = {}
        s.juge = None   # juge.Avis, quand il a assez appris
        s.vu, s.rates = {}, set()   # dernier résultat, et fichiers que rien n'a pu ouvrir

    def vec(s, nom, dim):
        if nom not in s.V:
            s.V[nom] = B.Vecteurs(nom, dim)
        return s.V[nom]

    def journaux(s):
        return list(s.J.values())

    def flush(s):
        for j in s.J.values():
            j.flush()

    def reste(s, L, Q):
        """[(clé, fiche, parties à faire)], les plus récentes d'abord ; le contrôle intime passe avant tout le reste."""
        R = []
        for k, x in L.items():
            g = '%d-%d' % x[1:3]
            t = [p for p, v in Q.items() if not s.J[p].a(k, g + '|' + v)]
            if t:
                R.append((k, x, t))
        return sorted(R, key=lambda z: ('intime' not in z[2], -z[1][2]))

    def une(s, k, x, parties, Q, r):
        """Analyse une photo ou une vidéo. Un fichier illisible est noté comme vu, sans résultat."""
        import apercus
        p = x[3]
        try:
            I = [apercus.ouvre(p)] if B.est_image(p) else apercus.film(p)
        except OSError:
            return False   # fichier inaccessible pour l'instant : nouvel essai au prochain passage
        except Exception as e:   # fichier abîmé : il ne doit pas bloquer les autres
            B.dit('illisible :', B.ext(p), type(e).__name__)
            I = []
        I = [i for i in I if i is not None]
        s.vu = calcule(k, x[1], x[2], I, B.est_image(p), parties, Q, r)
        s.garde(k, x, Q, s.vu)
        if not I:
            s.rates.add(k)
        return bool(I)

    def garde(s, k, x, Q, v):
        """Range un résultat : les empreintes dans leur fichier, le reste dans les journaux."""
        g = '%d-%d|' % x[1:3]
        for q, y in v.items():
            if q == 'visages' and y:
                mot = Q[q].split('-')[0]
                y = [z[:-1] + [s.vec('visages-' + mot, 512 if mot == 'insightface' else 128).met(z[-1])] for z in y]
            elif q == 'animaux' and y:
                y = [z[:-1] + [s.vec('animaux', 768).met(z[-1])] for z in y]
            elif q == 'objets' and y is not None:
                y = s.vec('objets', 768).met(y)
            elif q == 'image' and y:
                y = [-1 if y[0] is None else s.vec('signatures', 1024).met(y[0])] + y[1:]
            s.J[q].met(k, g + Q[q], y)


def calcule(k, taille, date, I, photo, parties, Q, r):
    """{partie: résultat} pour les images d'une photo ou d'une vidéo, empreintes comprises. N'écrit rien : sert aussi sur l'ordinateur de l'utilisateur (ordi.py)."""
    import vision as W
    im = I[len(I) // 2] if I else None
    h, w = im.shape[:2] if I else (1, 1)
    v = {q: None for q in parties}
    if I and 'intime' in v:
        a, m, q = -1, 0, 'poitrine'
        for i in I:
            if 'image' in Q['intime']:
                a = max(a, W.entiere(i))
            if 'nudenet' in Q['intime']:
                c, n = W.corps(i)
                m, q = max((m, q), (c, n))
        v['intime'] = [round(a, 4), round(m, 4), q]
    if I and 'visages' in v:
        v['visages'] = []
        for b, n, net, e in W.visages(im, Q['visages'].split('-')[0], r['iaTaille'], r['iaPasses']):
            f = hashlib.sha1(f'{k}|{taille}|{date}|{b.round(2).tolist()}'.encode()).hexdigest()[:12]
            v['visages'].append([f, [round(float(z), 4) for z in b], round(n, 3), round(net), e])
    if I and 'animaux' in v:
        v['animaux'] = []
        for esp, n, b in W.animaux(im):
            if b[2] - b[0] >= 24 and b[3] - b[1] >= 24:
                f = hashlib.sha1(f'{k}|{taille}|{esp}|{b.round().tolist()}'.encode()).hexdigest()[:12]
                v['animaux'].append([f, esp, [round(float(z), 4) for z in b / [w, h, w, h]], round(n, 3), W.allure(im, b)])
    if I and 'objets' in v:
        v['objets'] = W.contenu(im)
    if I and 'image' in v:
        import cv2
        sg = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (32, 32), interpolation=cv2.INTER_AREA) if photo else None
        v['image'] = [sg.reshape(-1) if photo else None, round(w / h, 4), [round(float(z)) for z in im.reshape(-1, 3).mean(0)], mesure(im) if photo else None, teinte(k, im)]
    return v


def montrable(A, k, r, v=None):
    """Peut-on montrer cette photo dans le radar de l'app ? Jamais avant la fin de son contrôle, ni si le contrôle le plus prudent a un doute."""
    if r['iaIntime'] == 'non':
        return True
    x = (v or {}).get('intime') or A.J['intime'].v(k)
    return bool(x) and x[0] < LV['high'][0] and x[1] < LV['high'][1] and not (A.juge and A.juge.soupconne(k))


def trouve(v):
    """(visages, animaux) d'un résultat."""
    return len(v.get('visages') or ()), len(v.get('animaux') or ())


def signalee(A, k, r):
    """Vraie si le contrôle automatique met de côté une photo qui arrive. Le juge personnel, s'il a appris, écarte les fausses alertes habituelles et rattrape les cas limites."""
    x = A.J['intime'].v(k)
    a, m = LV.get(r['level'], LV['high'])
    if not x:
        return False
    if x[0] >= a or x[1] >= m:
        return not (A.juge and A.juge.blanchit(k))
    return bool(A.juge and A.juge.soupconne(k))


def publie(A, L, cf, r, prive, rv=()):
    """private.json (photos signalées ou gardées privées) et teintes.bin."""
    vus, pr = 0, []
    pris = set()
    for k, x in L.items():
        v = A.J['intime'].v(k)
        vus += k in A.J['intime'].d
        if v and (v[0] >= .15 or v[1] >= .2):
            pris.add(k)
            pr.append([k, v[0], v[1], v[2]])
    ix = {i[4]: i for i in B.lit('index.json')['items']}
    if A.juge:
        A.juge.charge([x[0] for x in pr])
    pr = [[k, a, m, w, ix[k][1], ix[k][2], ix[k][3], ix[k][0]] + ([0] if A.juge and k not in rv and A.juge.blanchit(k) else []) for k, a, m, w in pr if k in ix]   # 0 : fausse alerte reconnue, l'app ne la montre plus
    for k, e in prive.items():   # fichiers rangés hors de la photothèque, ou retenus avant l'import
        if k not in ix:
            v = [-2, 0, ''] if e.get('ou') else list(A.J['intime'].v(k) or [-1, 0, ''])   # -2 : gardée privée, ce n'est pas une note
            if v[0] >= 0 and v[0] < LV['low'][0] and v[1] < LV['low'][1] and A.juge and A.juge.soupconne(k):
                v[0] = LV['low'][0]   # signalée par le seul juge : l'app doit la montrer aussi
            pr.append([k, *v, e['d'], e['ok'], e['s'], e['p']])
    de = B.lit('ia/deposants.json', {})
    d = dict(root='/photo/', items=pr, de={x[0]: de[x[0]] for x in pr if de.get(x[0], cf['proprietaire']) != cf['proprietaire']}, scanned=vus, total=len(L), ou={k: e['ou'] for k, e in prive.items() if e.get('ou')})
    if d != B.lit('private.json'):
        B.ecrit('private.json', d)
    t = b''.join(bytes.fromhex(v[4]) for k in L for v in [A.J['image'].v(k)] if v)
    f = B.data() + '/teintes.bin'
    if t and (not os.path.exists(f) or open(f, 'rb').read() != t):
        m = os.umask(0o077)
        open(f + '.tmp', 'wb').write(t)
        os.replace(f + '.tmp', f)
        os.umask(m)
