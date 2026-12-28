"""Chemins, fichiers JSON, configuration et journaux communs à tout le moteur. Python 3.8, bibliothèque standard seulement."""
import glob, json, os, re, struct, sys, time

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.environ.get('SYPHOTOS_RACINE', '')   # seulement pour les essais : un dossier qui contient photo/ et homes/
UTF = dict(encoding='utf8', errors='surrogateescape')
IMG = {'.jpg', '.jpeg', '.heic', '.heif', '.png', '.tif', '.tiff', '.webp', '.bmp', '.gif'}
VID = {'.mov', '.mp4', '.m4v', '.3gp', '.avi', '.mpg', '.mpeg', '.wmv', '.mts'}
_vol = {}


def compte():
    """Compte DSM qui lance le moteur : c'est le propriétaire de la photothèque."""
    if os.environ.get('SYPHOTOS_COMPTE'):
        return os.environ['SYPHOTOS_COMPTE']
    import pwd
    return pwd.getpwuid(os.getuid()).pw_name


def partage(nom):
    """Emplacement réel d'un dossier partagé DSM, par exemple photo -> /volume1/photo. '' s'il est absent."""
    if nom not in _vol:
        essais = [RACINE + '/' + nom] if RACINE else ['/var/services/' + nom] + sorted(glob.glob('/volume[0-9]*/' + glob.escape(nom)))
        _vol[nom] = next((os.path.realpath(x) for x in essais if os.path.isdir(x)), '')
    return _vol[nom]


def reel(cle):
    """Chemin DSM (/photo/2024/a.jpg) -> chemin sur le disque."""
    nom, _, reste = cle.lstrip('/').partition('/')
    d = partage(nom)
    if not d or '..' in reste.split('/'):
        raise FileNotFoundError(cle)
    return d + '/' + reste if reste else d


def home(u):
    return reel('/homes/' + u)


def data():
    d = home(compte()) + '/SyPhotos'
    os.makedirs(d + '/ia', 0o700, exist_ok=True)
    return d


def lit(nom, defaut=None, dossier=None):
    try:
        with open((dossier or data()) + '/' + nom, **UTF) as f:
            return json.load(f)
    except FileNotFoundError:
        return defaut


def ecrit(nom, valeur, dossier=None):
    """Écriture en deux temps : l'app ne lit jamais un fichier à moitié écrit."""
    p = (dossier or data()) + '/' + nom
    m = os.umask(0o077)
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + '.tmp', 'w', **UTF) as f:
            json.dump(valeur, f, ensure_ascii=False, separators=(',', ':'))
            f.flush()
            os.fsync(f.fileno())
        os.replace(p + '.tmp', p)
    finally:
        os.umask(m)


def maintenant():
    return time.strftime('%Y-%m-%dT%H:%M:%S')


def dit(*a):
    print(maintenant(), *a, flush=True)


# Tout ce qui agit sur les fichiers de l'utilisateur est à 0 tant qu'il ne l'a pas activé lui-même.
REGLAGES = dict(ia=1, iaVisages=1, iaIntime='deux', iaAnimaux=1, iaObjets=1, iaJuge=1, jugeFamille=0, iaDoublons=1, iaRatees=1, iaQuand='toujours', iaSeuil='normal', iaCoeurs=2,
                iaTaille=640, iaPasses=2, level='high', alerte=1, telSeuil=14, partageOk=0, direct=1, tele=0, teleFilms=0, pretPriv=0, lienPub=0, maj=1, majGo=0,
                importTel=0, videPerso=0, rangePrive=0, inscrAuto=0, nomFormat='', nomTout=0)
CONFIG = dict(v=1, proprietaire='', dossiers=['/photo'], ignores=[], perso=0, comptes=[], analyse=0, modeles={}, licences={})


def config():
    """config.json, écrit par l'assistant de l'app. None tant que l'assistant n'est pas terminé."""
    c = lit('config.json')
    if not isinstance(c, dict) or c.get('proprietaire') != compte():
        return None
    c = {**CONFIG, **c}
    c['dossiers'] = [d.rstrip('/') for d in c['dossiers'] if isinstance(d, str) and re.fullmatch(r'/[^/]+(/[^/]+)*/?', d) and '..' not in d.split('/')]
    c['comptes'] = [u for u in c['comptes'] if isinstance(u, str) and re.fullmatch(r'[\w.@-]+( [\w.@-]+)*', u) and u not in ('.', '..')]
    return c


def corrections():
    """Réponses données dans l'app (noms, tris, réglages…). Un fichier illisible arrête le passage au lieu d'être pris pour vide."""
    return lit('corrections.json', {})


def reglages(co):
    return {**REGLAGES, **{k: v for k, v in (co.get('settings') or {}).items() if v is not None}}


def modifie(f):
    """Relit corrections.json juste avant d'écrire : l'app a pu enregistrer entre-temps."""
    co = corrections()
    if f(co) is not False:
        ecrit('corrections.json', co)
    return co


def ext(p):
    return os.path.splitext(p)[1].lower()


def est_image(p):
    return ext(p) in IMG


def sig(s):
    return '%d-%d' % (s.st_size, s.st_mtime_ns)


def tronc(p):
    """Chemin sans extension : une Live Photo et son clip ont le même."""
    return os.path.splitext(p)[0].lower()


def fnv(k):
    h = 0x811c9dc5
    for b in k.encode('utf8', 'replace'):
        h = (h ^ b) * 0x01000193 & 0xffffffff
    return h


class Journal:
    """Une ligne JSON par résultat : [clé, signature du fichier, valeur]. La dernière ligne l'emporte ; une ligne coupée par une extinction est ignorée."""

    def __init__(s, nom, seul=False):
        s.p = data() + '/ia/' + nom + '.jsonl'
        s.d = {}
        n = 0
        if os.path.exists(s.p):
            with open(s.p, **UTF) as f:
                for l in f:
                    try:
                        k, g, v = json.loads(l)
                    except ValueError:
                        continue
                    n += 1
                    if g is None:
                        s.d.pop(k, None)
                    else:
                        s.d[k] = (g, v)
        if seul:   # lecture seule : un autre programme peut être en train d'écrire
            return
        m = os.umask(0o077)
        if n > 2 * len(s.d) + 1000:
            with open(s.p + '.tmp', 'w', **UTF) as f:
                for k, (g, v) in s.d.items():
                    f.write(json.dumps([k, g, v], ensure_ascii=False) + '\n')
            os.replace(s.p + '.tmp', s.p)
        coupe = os.path.exists(s.p) and os.path.getsize(s.p) and open(s.p, 'rb').read()[-1:] != b'\n'
        s.f = open(s.p, 'a', **UTF)
        if coupe:
            s.f.write('\n')
        os.umask(m)

    def a(s, k, g):
        x = s.d.get(k)
        return x is not None and x[0] == g

    def v(s, k):
        x = s.d.get(k)
        return x and x[1]

    def met(s, k, g, v):
        s.d[k] = (g, v)
        s.f.write(json.dumps([k, g, v], ensure_ascii=False) + '\n')

    def ote(s, k):
        if s.d.pop(k, None):
            s.f.write(json.dumps([k, None, None], ensure_ascii=False) + '\n')

    def renomme(s, a, b):
        if a in s.d:
            g, v = s.d[a]
            s.met(b, g, v)
            s.ote(a)

    def flush(s):
        s.f.flush()


class Vecteurs:
    """Empreintes en demi-flottants, une ligne par numéro. Le numéro est noté dans le journal après l'écriture du vecteur."""

    def __init__(s, nom, dim):
        s.p, s.o = data() + '/ia/' + nom + '.f16', dim * 2
        s.dim = dim
        m = os.umask(0o077)
        s.f = open(s.p, 'ab')
        os.umask(m)
        s.n = os.path.getsize(s.p) // s.o
        s.f.truncate(s.n * s.o)

    def met(s, v):
        import numpy as np
        s.f.write(np.asarray(v, np.float16).tobytes())
        s.f.flush()
        s.n += 1
        return s.n - 1

    def lit(s, L):
        """Lignes demandées, normées."""
        import numpy as np
        if not len(L):
            return np.zeros((0, s.dim), np.float32)
        X = np.asarray(np.memmap(s.p, np.float16, 'r', shape=(s.n, s.dim))[np.asarray(L, int)], np.float32)
        return X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-6)


def clone(a, b):
    """Copie sans jamais écraser. Sur un volume Btrfs, le clone ne prend pas de place. Renvoie True si c'est un clone."""
    import fcntl, shutil
    s = os.stat(a)
    t = b + '.syphotos-partiel'
    c = False
    try:
        with open(a, 'rb') as f, open(t, 'wb') as g:
            try:
                fcntl.ioctl(g.fileno(), 0x40049409, f.fileno())
                c = True
            except OSError:
                shutil.copyfileobj(f, g, 1 << 20)
            g.flush()
            os.fsync(g.fileno())
        os.utime(t, ns=(s.st_atime_ns, s.st_mtime_ns))
        if os.path.getsize(t) != s.st_size:
            raise OSError('copie incomplète')
        os.link(t, b)   # échoue si b existe déjà
    finally:
        if os.path.lexists(t):
            os.unlink(t)
    return c


def deplace(a, b):
    """Déplace un fichier. D'un volume à l'autre : copie, comparaison octet par octet, puis seulement retrait."""
    import filecmp
    if os.path.lexists(b):
        raise FileExistsError(b)
    os.makedirs(os.path.dirname(b), exist_ok=True)
    try:
        os.link(a, b)
    except OSError:
        clone(a, b)
        if not filecmp.cmp(a, b, False):
            os.unlink(b)
            raise OSError('copie différente')
    os.unlink(a)


def libre(d, nom):
    """Premier nom libre dans d : a.jpg, a (2).jpg…"""
    b, e = os.path.splitext(nom)
    k = 1
    while os.path.lexists(d + '/' + nom):
        k += 1
        nom = f'{b} ({k}){e}'
    return nom


def outil():
    """Ajoute les bibliothèques téléchargées par l'app au chemin de Python. Renvoie False si elles manquent."""
    d = data() + '/ia/lib'
    if os.path.isdir(d) and d not in sys.path:
        sys.path.insert(0, d)
    try:
        import cv2, numpy, onnxruntime   # noqa: F401
        return True
    except ImportError:
        return False
