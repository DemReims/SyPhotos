"""Veille entre deux passages : prend en compte en moins d'une minute ce qui vient d'être ajouté ou décidé dans l'app.
   Ne décide de rien : lance seulement un passage court du moteur quand quelque chose a changé. Lancée par syphotos.py, un seul exemplaire, prolongé d'heure en heure tant que la tâche planifiée passe. Se coupe dans les réglages."""
import fcntl, hashlib, json, os, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as B
import famille, fichiers, liens

TOUR, DUREE = 6, 3500
REPONSES = ('reviews', 'albums', 'partage', 'cache', 'prete')
PROCHE = ('trash', 'dates', 'albums', 'names', 'faces', 'priv', 'avis', 'prete')


def empreinte(x):
    return hashlib.md5(json.dumps(x, sort_keys=True).encode()).hexdigest()


class Veille:
    def __init__(s, cf):
        s.cf, s.vu, s.e, s.a, s.tel, s.faits, s.dem = cf, None, None, 0, 0, set(), {}
        s.tour(debut=True)

    def demande(s):
        """« Analyser maintenant », « Relancer » ou « Réessayer » vient d'être touché dans l'app : vrai une seule fois par demande."""
        r = B.corrections().get('settings') or {}
        e = B.lit('ia/etat.json', {})
        d = {k: r.get(k) or 0 for k in ('iaGo', 'iaVis', 'illRe')}
        neuf = any(d[k] and d[k] != s.dem.get(k) and d[k] != e.get(z) for k, z in (('iaGo', 'go'), ('iaVis', 'vis'), ('illRe', 're')))
        s.dem = d
        return neuf

    def dates(s):
        L = [B.data() + '/corrections.json'] + [B.partage('homes') + f'/{u}/SyPhotos/moi.json' for u in famille.comptes(s.cf)]
        R = []
        for p in L:
            try:
                R.append((p, os.stat(p).st_mtime_ns))
            except OSError:
                pass
        return R

    def lu(s, p):
        try:
            with open(p, **B.UTF) as f:
                d = json.load(f)
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return None

    def tour(s, debut=False):
        """Vrai quand il faut lancer un passage court."""
        t, m = time.time(), s.dates()
        if m != s.vu:
            L = [(p, s.lu(p)) for p, _ in m]
            if any(d is None and p.endswith('/corrections.json') for p, d in L):
                return False   # écriture en cours : relu au tour suivant
            e = empreinte([(p, {k: (d or {}).get(k) for k in (REPONSES if p.endswith('/corrections.json') else PROCHE)}, [((d or {}).get('settings') or {}).get(k) for k in ('partageOk', 'tele', 'teleFilms', 'pretPriv', 'maj', 'majGo')] if p.endswith('/corrections.json') else None) for p, d in L])
            if not debut and e != s.e:
                s.a = t + 10   # laisse finir une série de réponses
            s.vu, s.e = m, e
        if t - s.tel > 30:   # envois des téléphones et dépôts déjà acceptés
            s.tel = t
            co = B.corrections()
            N = {(k, x[1], x[2]) for k, x in fichiers.arrivees(s.cf, B.reglages(co), co).items()}
            if not debut and N - s.faits:
                s.a = s.a or t
            s.faits |= N
        return bool(s.a and t >= s.a)


def passage():
    """0 : fait. 3 : un passage est déjà en cours, il est prévenu."""
    with open(B.data() + '/ia/journal.txt', 'a') as j:
        return subprocess.run([sys.executable, '-B', B.ICI + '/syphotos.py', '--direct', '--rapide'], stdin=subprocess.DEVNULL, stdout=j, stderr=subprocess.STDOUT).returncode


def main():
    cf = B.config()
    if not cf or os.getuid() == 0 and not B.RACINE:
        return
    v = open(B.data() + '/ia/verrou-direct', 'w')
    try:
        fcntl.flock(v, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return
    os.nice(10)
    w, wl, fin, moi, dernier = Veille(cf), liens.Veille(), time.time() + DUREE, os.stat(__file__).st_mtime_ns, 0
    while True:
        time.sleep(TOUR)
        if time.time() > fin:   # se prolonge tant que la tâche planifiée existe : pas de trou entre deux veilles
            if time.time() - B.lit('ia/vu.json', {}).get('t', 0) > 1200:
                return
            fin = time.time() + DUREE
        if not os.path.exists(__file__) or os.stat(__file__).st_mtime_ns != moi:   # app mise à jour ou retirée : laisse la place
            return
        try:
            if wl.tour():
                wl.p = liens.lance()
        except (OSError, ValueError) as e:
            B.dit('liens :', type(e).__name__)
        try:
            if w.demande():   # passage complet, tout de suite
                open(B.data() + '/ia/appel', 'w').close()
                subprocess.run([sys.executable, '-B', B.ICI + '/syphotos.py'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                continue
            if not w.tour() or time.time() - dernier < 20:
                continue
            w.cf = B.config() or w.cf
            co = B.corrections()
            if not B.reglages(co)['direct']:
                return
            w.a, dernier = 0, time.time()
            if passage() == 3:
                open(B.data() + '/ia/appel', 'w').close()
            r = B.reglages(co)
            if set(fichiers.arrivees(w.cf, r, co, 0)) - set(fichiers.arrivees(w.cf, r, co)):
                w.a = time.time() + 20   # un ajout trop récent pour être rangé : on y revient
        except (OSError, ValueError) as e:
            B.dit('veille :', type(e).__name__, e)


if __name__ == '__main__':
    main()
