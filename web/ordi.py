#!/usr/bin/env python3
"""SyPhotos : prête le processeur ou la carte graphique de cet ordinateur à ton NAS, pour analyser tes photos plus vite.
   Windows, Mac ou Linux, avec Python 3.9 ou plus. À lancer dans un terminal :   python3 -I SyPhotos-ordinateur.py
     --processeur   n'utilise pas la carte graphique
     --effacer      retire de cet ordinateur tout ce que l'outil y a installé
   Une seule connexion SSH, avec ton compte du NAS. C'est SSH qui demande le mot de passe : cet outil ne le voit jamais.
   Les aperçus de tes photos passent en mémoire et ne sont pas gardés. Rien n'est envoyé ailleurs."""
import base64, collections, hashlib, json, os, platform, queue, re, shutil, subprocess, sys, threading, time

NAS = {}   # rempli par l'app au téléchargement : hote, port, compte, processeur
DOS = os.path.join(os.path.expanduser('~'), '.syphotos-ordinateur')
MOTEUR = '/usr/bin/python3 -B /var/packages/SyPhotos/target/moteur/ordi.py'
WIN, MAC = os.name == 'nt', sys.platform == 'darwin'
CPU = 'CPUExecutionProvider'
CARTES = {'CUDAExecutionProvider': 'carte NVIDIA', 'DmlExecutionProvider': 'carte graphique (DirectML)', 'CoreMLExecutionProvider': 'puce graphique et neuronale du Mac'}
_224 = dict(batch_size=1, num_channels=3, height=224, width=224)
ENTREES = {'detection': (640, {}), 'recognition': (112, {}), 'sface': (112, {}), 'intime-corps': (640, {}), 'intime-image': (384, {}), 'animaux': (640, {}), 'ressemblance': (224, _224), 'objets': (224, _224)}


class Arret(Exception):
    pass


def dit(*a):
    print(*a, flush=True)


# --- Préparation : un Python à part, dans un dossier à soi. Le système n'est pas modifié.
def nvidia():
    try:
        return subprocess.run(['nvidia-smi', '-L'], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def paquets(processeur):
    """[(nom du choix, bibliothèques, taille approximative)], du plus rapide au plus sûr."""
    commun, L = ['numpy', 'opencv-python-headless'], []
    if not processeur:
        if WIN and platform.machine().lower() in ('amd64', 'x86_64'):
            L.append(('directml', commun + ['onnxruntime-directml'], '150 Mo'))
        elif not WIN and not MAC and platform.machine() == 'x86_64' and nvidia():
            L.append(('cuda', commun + ['onnxruntime-gpu[cuda,cudnn]'], '3 Go'))
    return L + [('base', commun + ['onnxruntime'], '150 Mo')]


def python_a_part(processeur):
    """Chemin du Python préparé pour l'outil. Demande l'accord avant d'installer."""
    dernier = None
    for nom, P, taille in paquets(processeur):
        d = os.path.join(DOS, 'python-' + nom)
        py = os.path.join(d, 'Scripts', 'python.exe') if WIN else os.path.join(d, 'bin', 'python')
        if os.path.exists(os.path.join(d, 'pret')) and os.path.exists(py):
            return py
        dit(f'\nPremière utilisation : environ {taille} de bibliothèques libres à télécharger depuis pypi.org\n({", ".join(P)}), dans le dossier {DOS}')
        if input('Tape o puis Entrée pour accepter : ').strip().lower() not in ('o', 'oui', 'y', 'yes'):
            raise Arret('Rien n’a été installé.')
        try:
            subprocess.run([sys.executable, '-m', 'venv', '--clear', d], check=True)
            subprocess.run([py, '-m', 'pip', 'install', '--quiet', '--disable-pip-version-check', '--only-binary', ':all:', *P], check=True)
            subprocess.run([py, '-c', 'import cv2, numpy, onnxruntime'], check=True)
        except (OSError, subprocess.CalledProcessError) as e:
            dernier = e
            dit('Cette installation n’a pas abouti.' + (' Essai avec le processeur.' if nom != 'base' else ''))
            continue
        open(os.path.join(d, 'pret'), 'w').close()
        return py
    aide = ' Sous Windows, installe aussi « Visual C++ Redistributable » depuis le site de Microsoft.' if WIN else ' Sous Debian ou Ubuntu, installe d’abord le paquet python3-venv.' if not MAC else ''
    raise Arret('Installation impossible. Vérifie la connexion à Internet et la version de Python (3.9 à 3.13 conseillée).' + aide) from dernier


# --- Connexion
def demande(texte, defaut, forme):
    while True:
        v = input(f'{texte}{f" [{defaut}]" if defaut else ""} : ').strip() or str(defaut)
        if re.fullmatch(forme, v):
            return v
        dit('Ce n’est pas valable.')


HOTE, COMPTE = r'[A-Za-z0-9][A-Za-z0-9.:_-]{0,250}', r'[\w.@][\w.@ -]{0,120}'


def commande():
    h, c, p = str(NAS.get('hote', '')), str(NAS.get('compte', '')), str(NAS.get('port', 22))
    if not re.fullmatch(HOTE, h):
        h = demande('Adresse du NAS, par exemple 192.168.1.10', '', HOTE)
    if not re.fullmatch(COMPTE, c):
        c = demande('Ton compte sur le NAS', '', COMPTE)
    if not re.fullmatch(r'\d{1,5}', p):
        p = '22'
    ssh = shutil.which('ssh')
    if not ssh:
        raise Arret('SSH manque sur cet ordinateur.' + (' Windows : Paramètres, Système, Fonctionnalités facultatives, ajoute « Client OpenSSH ».' if WIN else ''))
    dit(f'\nConnexion à {h} avec le compte {c}.\nLa première fois, SSH demande de confirmer l’empreinte du NAS : tape yes. Puis tape le mot de passe de ton compte ; rien ne s’affiche pendant la frappe.\n')
    return [ssh, '-T', '-p', p, '-o', 'ServerAliveInterval=30', '-o', 'ServerAliveCountMax=6', '-l', c, h, MOTEUR]


class Lien:
    def __init__(s, cmd):
        s.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        s.v = threading.Lock()
        for _ in range(200):
            l = s.p.stdout.readline(4096)
            if l.strip() == b'SYPHOTOS-ORDI-1':
                return
            if not l:
                break
        s.p.wait()
        raise Arret('Connexion impossible. À vérifier : SSH est activé dans DSM (Panneau de configuration, Terminal et SNMP), ton compte est administrateur, le mot de passe est juste, et SyPhotos est à jour sur le NAS.')

    def dit(s, t, **k):
        e = json.dumps(dict(k, t=t)).encode()
        with s.v:
            s.p.stdin.write(len(e).to_bytes(4, 'big') + e)
            s.p.stdin.flush()

    def lis(s, n):
        b = s.p.stdout.read(n)
        if len(b) != n:
            raise Arret('La connexion avec le NAS s’est coupée. Relance la commande : ce qui est fait est gardé.')
        return b

    def recoit(s):
        d = json.loads(s.lis(int.from_bytes(s.lis(4), 'big')))
        o = [s.lis(n) for n in d.get('n', [])]
        if d['t'] == 'stop':
            raise Arret(d['m'])
        return d, o


# --- Modèles et choix du calculateur
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def modeles(L, M):
    """Copie les modèles depuis le NAS, une seule fois, et contrôle leur empreinte."""
    d = os.path.join(DOS, 'ia', 'modeles')
    os.makedirs(d, exist_ok=True)
    for f, t, h in M:
        if not re.fullmatch(r'[a-z-]+\.(onnx|json)', f):
            raise Arret('Nom de modèle inattendu.')
        p = os.path.join(d, f)
        if os.path.exists(p) and os.path.getsize(p) == t and sha(p) == h:
            continue
        L.dit('veux', f=f)
        n = 0
        with open(p + '.partiel', 'wb') as o:
            while True:
                e, b = L.recoit()
                if e['t'] != 'bout':
                    break
                o.write(b[0])
                n += len(b[0])
                print(f'\rCopie du modèle {f} : {n * 100 // max(t, 1)} %   ', end='', flush=True)
        print()
        if sha(p + '.partiel') != h:
            os.unlink(p + '.partiel')
            raise Arret('Un modèle est arrivé abîmé. Relance la commande.')
        os.replace(p + '.partiel', p)


def choisit(vision, noms, processeur):
    """Pour chaque modèle, la carte graphique n'est gardée que si elle est plus rapide et donne le même résultat que le processeur."""
    import numpy as np, onnxruntime as ort
    if hasattr(ort, 'preload_dlls'):
        try:
            ort.preload_dlls()
        except Exception:
            pass
    carte = next((c for c in CARTES if c in ort.get_available_providers()), None)
    if processeur or not carte:
        return 'processeur'
    dit('Essai de la carte graphique sur chaque modèle…')
    rng, gagne = np.random.RandomState(1), 0
    for n in [n for n in noms if n in ENTREES]:
        t, fixe = ENTREES[n]
        x = np.repeat(np.repeat(rng.rand(1, 3, t // 16, t // 16), 16, 2), 16, 3).astype(np.float32) * (255 if n in ('animaux', 'sface') else 1)
        R = []
        for P in ([CPU], [carte, CPU]):
            vision._s.pop(n, None)
            vision.PAR[n] = P
            try:
                s = vision.ses(n, fixe)
                e = {s.get_inputs()[0].name: x}
                s.run(None, e)
                a = time.perf_counter()
                for _ in range(3):
                    r = s.run(None, e)
                R.append((time.perf_counter() - a, r, s))
            except Exception:
                R.append((9e9, None, None))
        bon = R[1][1] is not None and R[1][0] < .9 * R[0][0] and all(pareil(np, a, b) for a, b in zip(R[0][1], R[1][1]))
        vision.PAR[n], vision._s[n] = ([carte, CPU], R[1][2]) if bon else ([CPU], R[0][2])
        gagne += bon
        dit(f'  {n} : ' + (f'carte graphique, {R[0][0] / R[1][0]:.1f} fois plus rapide' if bon else 'processeur'))
    return (CARTES[carte] + ' et processeur') if gagne else 'processeur'


def pareil(np, a, b):
    a, b = np.asarray(a, np.float64).ravel(), np.asarray(b, np.float64).ravel()
    if a.shape != b.shape or not np.isfinite(b).all():
        return False
    return float(np.linalg.norm(a - b)) <= .02 * float(np.linalg.norm(a)) + 1e-6


# --- Travail
def decode(apercus, ext, b):
    import cv2, numpy as np
    im = apercus.heic(b) if ext in ('.heic', '.heif') else cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
    return None if im is None or min(im.shape[:2]) < 8 else apercus.reduit(im)


def plie(o):
    import numpy as np
    if isinstance(o, np.ndarray):
        return {'~': base64.b64encode(o.astype(np.float16).tobytes()).decode()}
    if isinstance(o, (list, tuple)):
        return [plie(x) for x in o]
    return o.item() if isinstance(o, np.generic) else o


def eveille():
    """Empêche la mise en veille tant que l'outil travaille."""
    try:
        if MAC:
            subprocess.Popen(['caffeinate', '-i', '-w', str(os.getpid())])
        elif WIN:
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    except (OSError, AttributeError):
        pass


def duree(s):
    return f'{s / 3600:.0f} h {s % 3600 // 60:02.0f}' if s >= 3600 else f'{max(1, s / 60):.0f} min'


def travaille(L, processeur=False):
    while True:
        d, o = L.recoit()
        if d['t'] == 'bonjour':
            break
        dit(d.get('m', ''))
    code = os.path.join(DOS, 'code')
    os.makedirs(code, exist_ok=True)
    for n, b in zip(d['code'], o):
        if not re.fullmatch(r'[a-z]+\.py', n):
            raise Arret('Fichier inattendu.')
        with open(os.path.join(code, n), 'wb') as f:
            f.write(b)
    if not d['total']:
        L.dit('fini')
        dit('Tout est déjà analysé : ton NAS n’a pas besoin d’aide.')
        return 0
    modeles(L, d['modeles'])
    sys.dont_write_bytecode = True
    sys.path.insert(0, code)
    import base as B
    B.data = lambda: DOS
    import cv2, analyse, apercus, vision   # le même calcul que sur le NAS
    vision.COEURS = max(1, (os.cpu_count() or 2) - 1)
    cv2.setLogLevel(0) if hasattr(cv2, 'setLogLevel') else None
    ou = choisit(vision, [m[0][:-5] for m in d['modeles'] if m[0].endswith('.onnx')], processeur)
    L.dit('pret', appareil=f'{platform.system().replace("Darwin", "Mac")}, {ou}')
    eveille()
    dit(f'\n{d["total"]} photos et vidéos à analyser, avec : {ou}.\nTu peux arrêter quand tu veux avec Ctrl + C : ce qui est fait est gardé.\n')
    F, panne = queue.Queue(16), []

    def lecteur():
        try:
            while True:
                x = L.recoit()
                if x[0]['t'] == 'image':
                    F.put(x)
                elif x[0]['t'] == 'fin':
                    break
        except Exception as e:
            panne.append(e)
        F.put(None)

    threading.Thread(target=lecteur, daemon=True).start()
    n, rates, t0, vu, H = 0, 0, time.time(), 0, collections.deque(maxlen=200)
    while True:
        x = F.get()
        if x is None:
            break
        e, o = x
        v = None
        try:
            I = [i for i in (decode(apercus, e['ext'], b) for b in o) if i is not None]
            if I:
                v = {q: plie(y) for q, y in analyse.calcule(e['k'], e['taille'], e['date'], I, e['photo'], e['parties'], d['Q'], d['r']).items()}
        except Exception as z:   # le NAS essaiera lui-même
            if not rates:
                dit('\nUne photo n’a pas pu être lue ici, le NAS s’en chargera :', type(z).__name__)
        rates += v is None
        L.dit('resultat', i=e['i'], v=v)
        n += 1
        H.append(time.time())
        if time.time() - vu > 1:
            vu = time.time()
            p = (len(H) - 1) / max(H[-1] - H[0], 1e-3) if len(H) > 5 else n / max(vu - t0, 1e-3)
            print(f'\r{n} sur {d["total"]} · {p * 60:.0f} par minute · encore {duree(max(0, d["total"] - n) / max(p, 1e-3))}      ', end='', flush=True)
    if panne:
        raise panne[0]
    L.dit('fini')
    while L.recoit()[0]['t'] != 'merci':
        pass
    dit(f'\n\nTerminé : {n - rates} photos et vidéos analysées en {duree(time.time() - t0)}.' + (f' {rates} restent au NAS.' if rates else ''))
    dit('Les résultats apparaîtront dans l’app après le prochain passage du NAS. Tu peux maintenant couper SSH dans DSM.')
    return n - rates


def main():
    if '--effacer' in sys.argv:
        if os.path.isdir(DOS) and input(f'Effacer {DOS} et tout son contenu ? Tape o puis Entrée : ').strip().lower() in ('o', 'oui'):
            shutil.rmtree(DOS)
            dit('Effacé.')
        return 0
    if sys.version_info < (3, 9):
        raise Arret('Il faut Python 3.9 ou plus récent.')
    processeur = '--processeur' in sys.argv or bool(NAS.get('processeur'))
    if '--interne' not in sys.argv:
        dit('SyPhotos : aide de l’ordinateur')
        os.makedirs(DOS, 0o700, exist_ok=True)
        py = python_a_part(processeur)
        p = subprocess.Popen([py, '-I', os.path.abspath(__file__), '--interne', *(['--processeur'] if processeur else [])])
        while True:
            try:
                return p.wait()
            except KeyboardInterrupt:   # l'autre programme reçoit aussi Ctrl + C et s'arrête proprement
                continue
    L = Lien(commande())
    travaille(L, processeur)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        dit('\n\nArrêté. Ce qui est fait est gardé : relance la même commande pour continuer.')
        sys.exit(130)
    except (Arret, BrokenPipeError, EOFError) as e:
        dit('\n' + (str(e) or 'La connexion avec le NAS s’est coupée. Relance la commande : ce qui est fait est gardé.'))
        sys.exit(1)
