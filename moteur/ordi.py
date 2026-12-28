"""Aide de l'ordinateur : l'utilisateur prête le processeur ou la carte graphique de son ordinateur pour aller plus vite que le NAS.
   Son ordinateur ouvre une connexion SSH avec son propre compte et lance ce fichier (l'outil : ui/ordi.py). Le NAS lui envoie les modèles et les aperçus,
   l'ordinateur renvoie les résultats. Ils attendent dans ia/ordi/ : le passage habituel du moteur, seul à écrire dans les journaux, les range ensuite."""
import base64, glob, json, os, subprocess, sys, threading, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as B

CODE = ('base.py', 'modeles.py', 'vision.py', 'apercus.py', 'analyse.py')   # envoyés à l'ordinateur : même calcul que sur le NAS
GROS = 60 << 20
SILENCE = 90   # secondes sans nouvelles : l'ordinateur est parti


def vivant():
    try:
        return time.time() - os.stat(B.data() + '/ia/ordi.json').st_mtime < SILENCE
    except OSError:
        return False


def recu():
    return sorted(glob.glob(glob.escape(B.data()) + '/ia/ordi/*.jsonl'))


def plie(o):
    """Une empreinte devient du texte : les mêmes demi-flottants que dans les fichiers du NAS."""
    import numpy as np
    return {'~': base64.b64encode(np.asarray(o, np.float16).tobytes()).decode()}


def deplie(v, dim):
    import numpy as np
    a = np.frombuffer(base64.b64decode(v['~'], validate=True), np.float16)
    if len(a) != dim or not np.isfinite(a).all():
        raise ValueError('empreinte')
    return a


def verifie(v, Q):
    """Contrôle la forme d'un résultat venu de l'ordinateur et déplie ses empreintes."""
    nb = lambda L, n: isinstance(L, list) and len(L) == n and all(isinstance(z, (int, float)) and abs(z) < 1e9 for z in L)
    s = {}
    for q, y in v.items():
        if q not in Q:
            raise ValueError('partie')
        if y is None:
            raise ValueError('vide')
        if q == 'intime':
            if not (len(y) == 3 and nb(y[:2], 2) and y[2] in ('fesses', 'poitrine', 'sexe', 'anus')):
                raise ValueError(q)
        elif q == 'visages':
            d = 512 if Q[q].startswith('insightface') else 128
            y = [[str(f)[:12], b, n, net, deplie(e, d)] for f, b, n, net, e in y if nb(b, 4) and nb([n, net], 2)]
        elif q == 'animaux':
            y = [[str(f)[:12], str(p)[:20], b, n, deplie(e, 768)] for f, p, b, n, e in y if nb(b, 4) and nb([n], 1)]
        elif q == 'objets':
            y = deplie(y, 768)
        elif q == 'image':
            sg, ra, mo, me, te = y
            if not (nb([ra], 1) and nb(mo, 3) and (me is None or nb(me, 4)) and len(bytes.fromhex(te)) == 13):
                raise ValueError(q)
            y = [sg and deplie(sg, 1024), ra, mo, me, te]
        s[q] = y
    return s


def prend(A, L, Q):
    """Range les résultats reçus. Une photo changée ou retirée entre-temps est ignorée : elle sera refaite."""
    n = 0
    for f in recu():
        with open(f, **B.UTF) as o:
            for l in o:
                try:
                    k, g, Qo, v = json.loads(l)
                    x = L.get(k)
                    v = {q: y for q, y in v.items() if x and '%d-%d' % x[1:3] == g and Q.get(q) == Qo.get(q) and q in Q and not A.J[q].a(k, g + '|' + Q[q])}
                    if v:
                        A.garde(k, x, Q, verifie(v, Q))
                        n += 1
                except (ValueError, TypeError, KeyError, AttributeError):
                    continue
        A.flush()
        os.unlink(f)
    if n:
        B.dit(n, 'photos analysées par l’ordinateur')
    return n


# --- Dialogue avec l'ordinateur : longueur, en-tête JSON, puis octets éventuels
def envoie(f, verrou, d, *octets):
    e = json.dumps({**d, 'n': [len(o) for o in octets]}).encode()
    with verrou:
        f.write(len(e).to_bytes(4, 'big') + e)
        for o in octets:
            f.write(o)
        f.flush()


def recoit(f):
    """(en-tête, [octets]) ou (None, []) à la fin de la connexion."""
    def lis(n):
        b = f.read(n)
        if len(b) != n:
            raise EOFError
        return b
    try:
        d = json.loads(lis(int.from_bytes(lis(4), 'big')))
        return d, [lis(n) for n in d.get('n', [])]
    except (EOFError, OSError, ValueError):
        return None, []


def image(p):
    """(nature, [octets]) : l'aperçu de DSM, sinon l'original. L'ordinateur le décode ; le NAS ne prépare que les vidéos et les très gros fichiers."""
    import apercus
    if B.est_image(p):
        v = apercus.vignette(p)
        s = v if v and not v.endswith('_SM.jpg') else p
        if os.path.getsize(s) <= GROS:
            with open(s, 'rb') as f:
                return B.ext(s), [f.read()]
        I = [apercus.ouvre(p)]
    else:
        I = apercus.film(p)
    import cv2
    return '.jpg', [cv2.imencode('.jpg', i, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tobytes() for i in I if i is not None]


class Session:
    def __init__(s, entree, sortie):
        s.e, s.s, s.v, s.vf = entree, sortie, threading.Lock(), threading.Lock()
        s.d = B.data() + '/ia/ordi/'
        os.makedirs(s.d, 0o700, exist_ok=True)
        s.f, s.faits, s.total, s.fini, s.t0, s.app, s.ouvert = None, 0, 0, False, time.time(), '', 0
        s.A, s.r, s.trouves, s.derniers = None, {}, [0, 0], []

    def dit(s, t, *o, **k):
        envoie(s.s, s.v, dict(k, t=t), *o)

    def signe(s):
        m = (time.time() - s.t0) / 60
        B.ecrit('ia/ordi.json', dict(t=time.time(), maj=B.maintenant(), appareil=s.app, faits=s.faits, reste=max(0, s.total - s.faits), parMin=round(s.faits / m) if m > .5 else 0, visages=s.trouves[0], animaux=s.trouves[1], t0=s.t0, derniers=s.derniers[-12:]))

    def tourne(s):
        """Rend lisibles par le moteur les résultats déjà reçus."""
        with s.vf:
            if s.f:
                s.f.close()
                os.replace(s.d + 'encours', s.d + '%d.jsonl' % time.time_ns())
                s.f = None

    def coeur(s):
        while not s.fini:
            s.signe()
            if time.time() - s.ouvert > 60:
                s.tourne()
            time.sleep(1 if B.RACINE else 4)

    def note(s, x):
        with s.vf:
            if not s.f:
                s.f, s.ouvert = open(s.d + 'encours', 'w', **B.UTF), time.time()
            s.f.write(json.dumps(x, ensure_ascii=False) + '\n')
            s.f.flush()

    def montre(s, k, v):
        """Pour le radar de l'app. Un résultat mal formé n'y paraît pas : le moteur le refusera aussi."""
        import analyse
        try:
            a, b = analyse.trouve(v)
            ok = analyse.montrable(s.A, k, s.r, v)
        except (TypeError, IndexError, KeyError):
            return
        s.trouves = [s.trouves[0] + a, s.trouves[1] + b]
        s.derniers = s.derniers[-11:] + [[k if ok else '', a, b]]

    def travail(s):
        """Ce que le NAS n'a pas encore analysé, photos d'abord. Attend que le moteur ait installé ses modèles."""
        import analyse, inventaire, modeles as M
        n = 0
        while True:
            cf = B.config()
            if not cf:
                raise SystemExit('Ce compte ne gère pas SyPhotos. Connecte-toi avec le compte qui l’a installé, et termine l’assistant dans l’app.')
            if not cf['analyse']:
                raise SystemExit('L’analyse est coupée : active-la dans SyPhotos, Réglages, Installation.')
            r = B.reglages(B.corrections())
            V = M.voulus(cf, r)
            if B.outil() and all(M.pret(m) for m in V):
                break
            if n >= 120:
                raise SystemExit('Le NAS n’a pas fini de télécharger ses modèles. Regarde Réglages, Analyse, puis recommence.')
            s.dit('attente', m='Le NAS télécharge ses modèles d’analyse…')
            n += 1
            time.sleep(15)
        Q, A, L, deja = analyse.quoi(cf, r), analyse.Analyse(True), inventaire.parcourt(cf), set()
        for f in recu():
            with open(f, **B.UTF) as o:
                for l in o:
                    try:
                        deja.add(tuple(json.loads(l)[:2]))
                    except ValueError:
                        pass
        R = [z for z in A.reste(L, Q) if (z[0], '%d-%d' % z[1][1:3]) not in deja]
        s.A, s.r = A, r
        R.sort(key=lambda z: ('intime' not in z[2], not B.est_image(z[1][3])))
        return r, Q, R, [x[0] for m in V for x in M.MODELES[m]], {x[0]: x[3] for m in V for x in M.MODELES[m]}

    def pousse(s, R):
        """Envoie les images. La connexion freine d'elle-même quand l'ordinateur est occupé."""
        try:
            for i, (k, x, parties) in enumerate(R):
                if s.fini:
                    return
                try:
                    e, o = image(x[3])
                except Exception as z:   # illisible ici : le moteur s'en occupera et le notera
                    B.dit('non envoyée :', B.ext(x[3]), type(z).__name__)
                    o = []
                if o:
                    s.dit('image', *o, i=i, k=k, taille=x[1], date=x[2], ext=e, photo=B.est_image(x[3]), parties=parties)
                else:
                    s.total -= 1
            s.dit('fin')
        except OSError:
            s.fini = True

    def main(s):
        import modeles as M
        if os.path.exists(s.d + 'encours'):   # laissé par une coupure
            s.f = open(s.d + 'encours', 'a', **B.UTF)
            s.f.write('\n')
            s.tourne()
        r, Q, R, F, H = s.travail()
        s.total = len(R)
        s.dit('bonjour', *(open(B.ICI + '/' + c, 'rb').read() for c in CODE), code=CODE, Q=Q, r={k: r[k] for k in ('iaTaille', 'iaPasses')}, total=len(R), modeles=[[f, os.path.getsize(M.chemin(f)), H[f]] for f in F])
        while True:
            d, _ = recoit(s.e)
            if not d or d['t'] == 'pret':
                break
            if d['t'] == 'veux' and d['f'] in F:
                with open(M.chemin(d['f']), 'rb') as f:
                    for b in iter(lambda: f.read(1 << 20), b''):
                        s.dit('bout', b)
                s.dit('bouts')
        if not d:
            return
        s.app, s.t0 = str(d.get('appareil', ''))[:80], time.time()
        s.signe()   # à partir d'ici, le moteur laisse l'analyse à l'ordinateur
        for f in (s.coeur, lambda: s.pousse(R)):
            threading.Thread(target=f, daemon=True).start()
        try:
            while True:
                d, _ = recoit(s.e)
                if not d or d['t'] == 'fini':
                    break
                if d['t'] == 'resultat' and 0 <= d['i'] < len(R):
                    k, x, parties = R[d['i']]
                    if d.get('v') and set(d['v']) <= set(parties):
                        s.note([k, '%d-%d' % x[1:3], Q, d['v']])
                        s.montre(k, d['v'])
                    s.faits += 1
        finally:
            s.fini = True
            s.tourne()
            try:
                os.unlink(B.data() + '/ia/ordi.json')
            except OSError:
                pass
            if not B.RACINE:   # range les résultats tout de suite, sans attendre le quart d'heure
                subprocess.run([sys.executable, '-B', B.ICI + '/syphotos.py'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if d:
            s.dit('merci', faits=s.faits)


def main():
    import fcntl
    entree, sortie = sys.stdin.buffer, os.fdopen(os.dup(1), 'wb')
    sortie.write(b'\nSYPHOTOS-ORDI-1\n')   # l'ordinateur saute tout ce que DSM a pu afficher avant
    sortie.flush()
    if os.getuid() == 0 and not B.RACINE:
        envoie(sortie, threading.Lock(), dict(t='stop', m='N’utilise pas le compte root : prends le tien.'))
        return 2
    os.umask(0o077)
    s = Session(entree, sortie)
    j = os.open(s.d + 'journal.txt', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.dup2(j, 1)
    os.dup2(j, 2)
    v = open(s.d + 'verrou', 'w')
    try:
        fcntl.flock(v, fcntl.LOCK_EX | fcntl.LOCK_NB)
        s.main()
        return 0
    except BlockingIOError:
        m = 'Un ordinateur aide déjà ce NAS.'
    except BrokenPipeError:
        return 1
    except (Exception, SystemExit) as e:
        B.dit('ARRÊT', type(e).__name__, e)
        m = str(e)[:300] or type(e).__name__
    try:
        s.dit('stop', m=m)
    except OSError:
        pass
    return 1


if __name__ == '__main__':
    sys.exit(main())
