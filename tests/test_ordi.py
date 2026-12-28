"""Aide de l'ordinateur, avec un faux NAS fabriqué et un tuyau à la place de SSH. python3 tests/test_ordi.py   (demande Pillow, numpy, cv2, onnxruntime et ffmpeg)
   MODELES=<dossier des .onnx> : compare aussi tous les modèles, calculés par le NAS et par l'ordinateur."""
import base64, importlib.util, json, os, shutil, subprocess, sys, tempfile, time

ICI = os.path.dirname(os.path.abspath(__file__))
MOT = os.path.realpath(ICI + '/../moteur')
R0 = tempfile.mkdtemp(prefix='syphotos-')
sys.path.insert(0, ICI)
sys.argv[1:] = [R0]
import fabrique
import numpy as np

fabrique.main()
MO = os.environ.get('MODELES', '')
ok, ko = 0, []


def T(nom, c, x=''):
    global ok
    ok += bool(c)
    print('ok   ' if c else 'ÉCHEC', nom, '' if c else x, flush=True)
    if not c:
        ko.append(nom)


def nas(MO='', **reglages):
    """Une copie du faux NAS, prête à analyser. Les dates des fichiers sont les mêmes d'une copie à l'autre."""
    r = tempfile.mkdtemp(prefix='syphotos-')
    shutil.copytree(R0, r, dirs_exist_ok=True)
    d = r + '/homes/proprio/SyPhotos'
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d + '/ia/modeles')
    open(d + '/ia/villes.tsv', 'w').close()
    json.dump(dict(v=1, proprietaire='proprio', dossiers=['/photo'], analyse=1, modeles=dict(visages='insightface'), licences=dict(insightface='2026', nudenet='2026') if MO else {}), open(d + '/config.json', 'w'))
    json.dump(dict(settings=dict(maj=0, direct=0, **({} if MO else dict(iaVisages=0, iaIntime='non', iaAnimaux=0, iaObjets=0)), **reglages)), open(d + '/corrections.json', 'w'))
    for f in os.listdir(MO) if MO else ():
        if f.endswith('.onnx'):
            os.symlink(os.path.realpath(MO + '/' + f), d + '/ia/modeles/' + f)
    return r


env = lambda r, u='proprio': {**os.environ, 'SYPHOTOS_RACINE': r, 'SYPHOTOS_COMPTE': u, 'SYPHOTOS_SANS_BTRFS': '1'}
SY = lambda r: r + '/homes/proprio/SyPhotos/'


def passe(r):
    p = subprocess.run([sys.executable, '-B', MOT + '/syphotos.py', '--direct'], capture_output=True, text=True, env=env(r))
    T('passage du moteur sans erreur', p.returncode == 0 and 'Error' not in p.stdout + p.stderr, p.stdout[-900:] + p.stderr[-900:])
    return p.stdout


def journaux(r):
    J = {}
    for q in ('visages', 'intime', 'animaux', 'objets', 'image'):
        J[q] = {}
        if os.path.exists(SY(r) + f'ia/{q}.jsonl'):
            for l in open(SY(r) + f'ia/{q}.jsonl'):
                if l.strip():
                    k, g, v = json.loads(l)
                    J[q][k] = (g, v)
    return J


def vec(r, nom, dim, i):
    return np.fromfile(SY(r) + f'ia/{nom}.f16', np.float16).reshape(-1, dim)[i].astype(np.float32)


# L'outil de l'utilisateur, chargé ici ; un tuyau remplace SSH
ou = tempfile.mkdtemp(prefix='syphotos-ordi-')
CLIENT = f'''
import importlib.util, sys
s = importlib.util.spec_from_file_location('outil', {os.path.realpath(ICI + '/../web/ordi.py')!r}); O = importlib.util.module_from_spec(s); s.loader.exec_module(O)
O.DOS = {ou!r}
O.eveille = lambda: None
'''


def client(r, avant='', processeur=False, u='proprio'):
    c = CLIENT + avant + f'''
try:
    print('FAITS', O.travaille(O.Lien([sys.executable, '-B', {MOT + '/ordi.py'!r}]), {processeur}))
except O.Arret as e:
    print('ARRET', e)
'''
    return subprocess.Popen([sys.executable, '-c', c], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env(r, u))


def sortie(p):
    return p.communicate(timeout=300)[0]


A, B_ = nas(MO), nas(MO)
p = client(B_)   # les deux calculs en même temps
passe(A)
s = sortie(p)
JA = journaux(A)
N = len(JA['image'])
T('l’ordinateur analyse toutes les photos', N > 10 and f'FAITS {N}' in s, s[-1500:])
T('aucun journal touché par l’ordinateur', not journaux(B_)['image'])
T('résultats en attente, présence effacée', len(os.listdir(SY(B_) + 'ia/ordi')) >= 3 and not os.path.exists(SY(B_) + 'ia/ordi.json'))
s = sortie(client(B_))
T('relancé avant le rangement : rien à refaire', 'déjà analysé' in s, s[-600:])
t = passe(B_)
T('résultats rangés par le moteur', f'{N} photos analysées par l’ordinateur' in t, t)
T('fichiers reçus effacés', not [f for f in os.listdir(SY(B_) + 'ia/ordi') if f.endswith('.jsonl')])
JB = journaux(B_)
for q in JA:
    if not JA[q]:
        continue
    T(f'{q} : mêmes photos, mêmes signatures', {k: v[0] for k, v in JA[q].items()} == {k: v[0] for k, v in JB[q].items()}, set(JA[q]) ^ set(JB[q]))
    pire, nb = 0, 0
    for k, (g, a) in JA[q].items():
        b = JB[q][k][1]
        photo = not k.endswith(('.mp4', '.mov'))
        if a is None or b is None:
            pire = max(pire, 9 * (a is not b))
        elif q == 'intime':
            pire = max(pire, abs(a[0] - b[0]), abs(a[1] - b[1]))
        elif q == 'image':
            pire = max(pire, *(abs(x - y) / 255 for x, y in zip(a[2], b[2])), 0 if a[1] == b[1] else 9)
            if photo:
                pire = max(pire, float(np.abs(vec(A, 'signatures', 1024, a[0]) - vec(B_, 'signatures', 1024, b[0])).max()) / 255)
        elif q == 'objets':
            pire = max(pire, 1 - float(vec(A, q, 768, a) @ vec(B_, q, 768, b)))
        elif len(a) != len(b):
            pire = 9
        else:
            nom, dim = ('visages-insightface', 512) if q == 'visages' else ('animaux', 768)
            for x, y in zip(sorted(a, key=lambda z: z[-3]), sorted(b, key=lambda z: z[-3])):
                nb += 1
                pire = max(pire, 1 - float(vec(A, nom, dim, x[-1]) @ vec(B_, nom, dim, y[-1])))
    T(f'{q} : même résultat que le NAS (écart {pire:.4f}{", %d trouvés" % nb if nb else ""})', pire < .02, pire)

# L'ordinateur est là : le moteur lui laisse l'analyse
C = nas()
json.dump(dict(t=time.time()), open(SY(C) + 'ia/ordi.json', 'w'))
passe(C)
T('ordinateur présent : le NAS n’analyse pas en double', not journaux(C)['image'])
T('la photothèque reste à jour pendant ce temps', len(json.load(open(SY(C) + 'index.json'))['items']) == N)
os.utime(SY(C) + 'ia/ordi.json', (1, 1))

# Coupure au milieu, puis reprise
coupe = '''
import os
n = [0]; dire = O.Lien.dit
def dit(s, t, **k):
    dire(s, t, **k)
    n[0] += t == 'resultat'
    if n[0] == 5: s.p.stdin.flush(); s.p.stdin.close(); s.p.wait(); os._exit(0)
O.Lien.dit = dit
'''
sortie(client(C, coupe))
f = [x for x in os.listdir(SY(C) + 'ia/ordi') if x.endswith('.jsonl')]
T('coupure : les 5 premiers résultats sont gardés', sum(len(open(SY(C) + 'ia/ordi/' + x).read().split()) > 0 for x in f) >= 1 and sum(l.startswith('[') for x in f for l in open(SY(C) + 'ia/ordi/' + x)) == 5, f)
s = sortie(client(C))
T('reprise : seulement la suite', f'FAITS {N - 5}' in s, s[-800:])

# Résultats abîmés ou piégés
v = lambda n: {'~': base64.b64encode(np.ones(n, np.float16).tobytes()).decode()}
k0 = sorted(JA['image'])[0]
g0 = JA['image'][k0][0].split('|')[0]
Q = {'image': '1'}
bon = [v(1024), 1.5, [1, 2, 3], [1, 2, 3, 4], '00' * 13]
D = nas()
os.makedirs(SY(D) + 'ia/ordi')
L = [[k0, g0, Q, {'image': [v(7), *bon[1:]]}], [k0, g0, Q, {'image': [{'~': '../..'}, *bon[1:]]}], [k0, g0, Q, {'image': 'x'}], [k0, g0, Q, {'autre': bon}], [k0, '1-1', Q, {'image': bon}],
     ['/photo/../../etc/passwd', g0, Q, {'image': bon}], [k0, g0, {'image': 'autre'}, {'image': bon}], [k0, g0, Q, {'image': [*bon[:4], 'zz']}], [k0, g0, Q, {'image': [{'~': base64.b64encode(np.full(1024, np.nan, np.float16).tobytes()).decode()}, *bon[1:]]}], [k0, g0, Q, {'image': None}], 5, None, [k0]]
open(SY(D) + 'ia/ordi/1.jsonl', 'w').write('\n'.join(json.dumps(x) for x in L) + '\n{"coup')
t = passe(D)
JD = journaux(D)['image']
T('résultats abîmés ou piégés ignorés, puis refaits par le NAS', 'par l’ordinateur' not in t and len(JD) == N and JD[k0][1][1:] == JA['image'][k0][1][1:], t)

# Radar, fichiers illisibles, demandes immédiates
et = json.load(open(SY(A) + 'ia/etat.json'))
T('radar : dernières photos et compte du lot', 0 < len(et['derniers']) <= 12 and et['lot']['fait'] == N and et['cours'] == '', et)
H = nas()
abime = H + '/photo/abime.jpg'
open(abime, 'wb').write(b'ceci n est pas une image' * 50)
os.utime(abime, (1.6e9, 1.6e9))
passe(H)
ill = json.load(open(SY(H) + 'ia/illisibles.json'))
T('fichier illisible noté, le reste est analysé', list(ill) == ['/photo/abime.jpg'] and len(journaux(H)['image']) == N + 1, ill)


def reessaie():
    c = json.load(open(SY(H) + 'corrections.json'))
    c['settings']['illRe'] = int(time.time() * 1000) + 9 * 10 ** 6   # horloge en avance
    json.dump(c, open(SY(H) + 'corrections.json', 'w'))
    passe(H)
    return json.load(open(SY(H) + 'ia/illisibles.json'))


T('« Réessayer » : toujours illisible, un seul essai', list(reessaie()) == ['/photo/abime.jpg'])
t = os.stat(abime)
bonne = open(next(H + k for k in sorted(JA['image']) if k.endswith('.jpg')), 'rb').read()
open(abime, 'wb').write(bonne)
T('réparé : relu et retiré de la liste', reessaie() == {} and journaux(H)['image']['/photo/abime.jpg'][1])
s = subprocess.run([sys.executable, '-c', f"""
import sys, json; sys.path.insert(0, {MOT!r})
import base as B, direct, analyse
v = direct.Veille(B.config()); v.demande()
r = [v.demande()]
c = B.corrections(); c['settings']['iaGo'] = 123; B.ecrit('corrections.json', c)
r += [v.demande(), v.demande()]
class J:
    def __init__(s, d): s.d = d
    def v(s, k): return s.d.get(k)
class A: J = dict(intime=J(dict(sure=[.01, 0, ''], doute=[.16, 0, ''], corps=[0, .21, 'x'], vide=None))); juge = None
R = B.REGLAGES
r += [analyse.montrable(A, k, R) for k in ('sure', 'doute', 'corps', 'vide', 'inconnue')] + [analyse.montrable(A, 'inconnue', R, dict(intime=[.9, 0, ''])), analyse.montrable(A, 'inconnue', R, dict(intime=[0, 0, '']))]
print(json.dumps(r))
"""], capture_output=True, text=True, env=env(H))
T('demande de l’app vue une fois ; radar : rien de douteux ni de non contrôlé', s.stdout.strip() == json.dumps([False, True, False, True, False, False, False, False, False, True]), s.stdout + s.stderr[-500:])

# Refus
s = sortie(client(D, u='autre')) if os.makedirs(D + '/homes/autre', exist_ok=True) is None else ''
T('autre compte refusé', 'Ce compte ne gère pas SyPhotos' in s, s[-400:])
E = nas()
json.dump({**json.load(open(SY(E) + 'config.json')), 'analyse': 0}, open(SY(E) + 'config.json', 'w'))
s = sortie(client(E))
T('analyse coupée : expliqué', 'L’analyse est coupée' in s, s[-400:])
import fcntl
os.makedirs(SY(C) + 'ia/ordi', exist_ok=True)
with open(SY(C) + 'ia/ordi/verrou', 'w') as f:
    fcntl.flock(f, fcntl.LOCK_EX)
    s = sortie(client(C))
T('un seul ordinateur à la fois', 'Un ordinateur aide déjà' in s, s[-400:])
s = subprocess.run([sys.executable, '-c', CLIENT + '''
for h, c in (('-oProxyCommand=x', 'a'), ('nas', '-x')):
    print(bool(O.re.fullmatch(O.HOTE, h) and O.re.fullmatch(O.COMPTE, c)))
try: O.Lien([sys.executable, '-c', 'print("Permission denied")'])
except O.Arret as e: print(e)
'''], capture_output=True, text=True).stdout
T('adresse ou compte piégé refusé, connexion ratée expliquée', s.count('False') == 2 and 'SSH est activé' in s, s)
# Le lancement complet, avec un faux programme ssh qui note ses arguments et lance le moteur ici
G = nas()
b = tempfile.mkdtemp(prefix='syphotos-ssh-')
with open(b + '/ssh', 'w') as f:
    f.write(f'#!/bin/sh\necho "$@" > {b}/vu\necho "Bienvenue sur le NAS"\nexec {sys.executable} -B {MOT}/ordi.py\n')
os.chmod(b + '/ssh', 0o755)
s = subprocess.run([sys.executable, '-c', CLIENT + "O.NAS = dict(hote='192.168.1.10', port=2222, compte='camille b', processeur=1)\nO.sys.argv = ['outil', '--interne']\nO.main()\n"], capture_output=True, text=True, env={**env(G), 'PATH': b + ':' + os.environ['PATH']})
v = open(b + '/vu').read()
T('commande ssh : port, compte et moteur', '-p 2222' in v and '-l camille b 192.168.1.10 /usr/bin/python3 -B /var/packages/SyPhotos/target/moteur/ordi.py' in v, v)
T('lancement complet, message d’accueil de DSM ignoré', f'Terminé : {N} photos' in s.stdout, s.stdout[-600:] + s.stderr[-600:])
for d in (R0, A, B_, C, D, E, G, H, b, ou):
    shutil.rmtree(d)
print(ok, 'réussis,', len(ko), 'en échec', ko)
sys.exit(bool(ko))
