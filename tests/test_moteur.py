"""Essais des actions sur les fichiers, dans un faux NAS fabriqué. python3 tests/test_moteur.py   (demande Pillow, numpy et ffmpeg)"""
import hashlib, json, os, shutil, subprocess, sys, tempfile, time

ICI = os.path.dirname(os.path.abspath(__file__))
R = tempfile.mkdtemp(prefix='syphotos-')
os.environ.update(SYPHOTOS_RACINE=R, SYPHOTOS_COMPTE='proprio', SYPHOTOS_SANS_BTRFS='1')
sys.path[:0] = [ICI + '/../moteur', ICI]
sys.argv[1:] = [R]
import fabrique
fabrique.main()
import base as B, analyse, famille, fichiers, lecture

D, ok, ko = R + '/homes/proprio/SyPhotos', 0, []


def T(nom, c, x=''):
    global ok
    ok += bool(c)
    print('ok   ' if c else 'ÉCHEC', nom, '' if c else x)
    if not c:
        ko.append(nom)


def photos(*ou):
    return {os.path.relpath(d + '/' + f, R): hashlib.md5(open(d + '/' + f, 'rb').read()).hexdigest() for o in ou or ('photo', 'homes') for d, _, F in os.walk(R + '/' + o) if '/SyPhotos' not in d for f in F}


def passe():
    p = subprocess.run([sys.executable, '-B', ICI + '/../moteur/syphotos.py', '--direct'], capture_output=True, text=True)
    if p.returncode or 'Traceback' in p.stdout + p.stderr or ' : ' in p.stdout and 'Error' in p.stdout:
        print(p.stdout, p.stderr)
    return p


def co(**k):
    c = B.corrections()
    for a, b in k.items():
        c.setdefault(a, {}).update(b)
        c[a] = {x: y for x, y in c[a].items() if y is not None}
    B.ecrit('corrections.json', c)


J = lambda n, d=D: json.load(open(d + '/' + n))
cles = lambda d=D: {i[4] for i in J('index.json', d)['items']}

depart = photos()
passe()
T('sans configuration : rien ne se passe', photos() == depart and not os.path.exists(D + '/index.json'))
json.dump(dict(v=1, proprietaire='proprio', dossiers=['/photo'], comptes=['zoe']), open(D + '/config.json', 'w'))
B.ecrit('corrections.json', dict(names={}))
passe()
T('réglages d’origine : aucun fichier touché', photos() == depart)
n0 = len(cles())
T('photothèque lue sur place', n0 == 31, n0)
T('aucun proche n’a accès', not os.path.exists(R + '/homes/zoe/SyPhotos') and not os.path.exists(R + '/homes/leo/SyPhotos'))
T('mots-clés lus', J('tags.json')['t'].count('famille') == 1)

# Téléphones
co(settings=dict(importTel=1))
passe()
neuves = [k for k in cles() if '/2024/' in k]
T('photos du téléphone copiées et datées', len(neuves) == 3 and all(k.startswith('/photo/2024/2024-06/') for k in neuves), neuves)
T('originaux du téléphone gardés', all(photos().get(k) == v for k, v in depart.items()))
T('compte d’origine noté', all(i[5] == ['zoe'] for i in J('index.json')['items'] if i[4] in neuves))
T('dépôts manuels en attente', not any('depot' in k for k in cles()))
passe()
T('deuxième passage neutre', len(cles()) == n0 + 3)
co(reviews={'/homes/zoe/Photos/A trier/depot_zoe.jpg': 'ok', '/homes/proprio/Photos/A trier/depot_proprio.jpg': 'private'})
passe()
T('dépôt « Pour tous » rangé, dépôt privé laissé', sum('depot_zoe' in k for k in cles()) == 1 and not any('depot_proprio' in k for k in cles()))
co(settings=dict(videPerso=1))
passe()
p = photos()
T('dossier du téléphone vidé après vérification', not any(k.startswith('homes/zoe/Photos/MobileBackup') for k in p))
T('contenu intact dans la photothèque', {v for k, v in depart.items() if 'zoe' in k} <= {v for k, v in p.items() if k.startswith('photo/')})
T('téléphone non choisi : intact', sum(k.startswith('homes/proprio/Photos/MobileBackup') for k in p) == 3)
z = R + '/homes/zoe/Photos/MobileBackup/iPhone/2024/06/IMG_3000.jpg'
shutil.copy2(R + '/photo/2024/2024-06/IMG_3000.jpg', z)
passe()
T('photo renvoyée par le téléphone : reconnue', len(cles()) == n0 + 4)
shutil.copy2(R + '/photo/2018/sans date.jpg', z)
im = os.stat(z)
os.utime(z, (im.st_atime, im.st_mtime + 5))
passe()
T('contenu déjà rangé sous un autre nom : pas de doublon', len(cles()) == n0 + 4)
co(settings=dict(importTel=0, videPerso=0))

# Photos privées
k = '/photo/2022/Noël/IMG_1000.jpg'
h = photos()[k[1:]]
co(reviews={k: 'private'})
passe()
T('privée, rangement coupé : fichier en place', k[1:] in photos())
co(settings=dict(rangePrive=1))
passe()
P = J('ia/privees.json')
q = f"{D}/Photos privées/{P[k]['f']}"
T('privée, rangement activé : sortie du dossier commun', k[1:] not in photos() and hashlib.md5(open(q, 'rb').read()).hexdigest() == h and k not in cles())
T('toujours visible par le propriétaire', any(i[0] == k for i in J('private.json')['items']) and J('private.json')['ou'][k].startswith('/home/SyPhotos/Photos privées/'))
co(reviews={k: None})
passe()
T('plus privée : revenue à sa place, identique', photos().get(k[1:]) == h and k in cles())

# Tags et dates dans les fichiers
a, b = '/photo/2019/2019-02 Vacances/IMG_0001.jpg', '/photo/2020/2020-01 Vacances/IMG_0008.jpg'
avant = photos()
co(tags={a: ['Été & mer', 'Zoé']}, dates={b: '2020-02-03'})
passe()
T('inscription coupée : fichiers intacts', photos() == avant)
co(settings=dict(inscrAuto=1))
passe()
x, y = open(R + a, 'rb').read(), open(R + b, 'rb').read()
T('tags écrits', set(lecture.mots(x)) == {'Été & mer', 'Zoé'}, lecture.mots(x))
T('date écrite', b'<photoshop:DateCreated>2020-02-03</photoshop:DateCreated>' in y)
from PIL import Image
T('image et EXIF inchangés', Image.open(R + a).getexif().get_ifd(0x8769)[0x9003].startswith('2019:02') and all(photos()[k] == v for k, v in avant.items() if k not in (a[1:], b[1:])))
T('image identique', fichiers.sauf_xmp(x) == fichiers.sauf_xmp(open(D + '/Originaux/' + J('ia/inscrits.json')[a]['o'], 'rb').read()))
co(settings=dict(inscrAuto=0, inscrRetour=5))
passe()
T('tout remis comme avant', photos() == avant)

# Fichier renommé dans DSM
co(reviews={a: 'ok'}, favs={a: 1})
n = '/photo/2019/Ski/montagne.jpg'
os.makedirs(R + '/photo/2019/Ski')
os.rename(R + a, R + n)
passe()
T('fichier renommé : réponses conservées', B.corrections()['favs'] == {n: 1} and B.corrections()['tags'].get(n) == ['Été & mer', 'Zoé'] and n in cles())
os.rename(R + '/photo', R + '/photo-absent')
r = passe()
T('dossier démonté : la liste reste', len(cles()) == n0 + 4 and J('ia/etat.json')['erreur'], r.stdout)
os.rename(R + '/photo-absent', R + '/photo')

# Nom des fichiers
import nommage
T('formats refusés', not any(map(nommage.valide, ('', 'photo', '{annee}/{mois}', '{inconnu}', '../{jour}', 5))))
T('élément absent : pas de séparateur en trop', nommage.nom('{annee}-{mois} {lieu} {original}', dict(annee='2024', mois='08', original='IMG_1')) == '2024-08 IMG_1')
avant, tel = photos(), '/photo/2024/2024-06/IMG_3001.jpg'
passe()
T('sans format : aucun nom changé', photos() == avant)
co(settings=dict(nomFormat='{annee}-{mois}-{jour}_{heure}-{minute}-{seconde}'), favs={tel: 1})
passe()
T('photo du téléphone renommée', '/photo/2024/2024-06/2024-06-11_09-00-01.jpg' in cles() and tel not in cles())
T('ses réponses suivent', '/photo/2024/2024-06/2024-06-11_09-00-01.jpg' in B.corrections()['favs'] and tel not in B.corrections()['favs'])
T('le reste garde son nom', {k: v for k, v in photos().items() if '/2024/' not in k} == {k: v for k, v in avant.items() if '/2024/' not in k})
shutil.copy2(R + '/photo/2021/2021-02 Vacances/IMG_0017.jpg', R + '/photo/2021/2021-02 Vacances/IMG_0017 bis.jpg')
open(R + '/photo/2021/2021-02 Vacances/IMG_0017.mov', 'wb').write(b'clip')
co(settings=dict(nomFormat='{annee}-{mois}-{jour} {evenement}', nomTout=1))
passe()
x = sorted(os.path.basename(k) for k in cles() if '/2021-02 Vacances/' in k)
T('toute la photothèque, homonymes et Live Photo', len(x) == 3 and all(k.startswith('2021-02-') and 'Vacances' in k for k in x) and len({os.path.splitext(k)[0] for k in x}) == 2, x)
T('sans date sûre : intact', '/photo/2018/sans date.jpg' in cles())
T('aucun contenu perdu', set(avant.values()) <= set(photos().values()))
T('téléphones intacts', all(photos().get(k) == v for k, v in avant.items() if k.startswith('homes/')))
m = photos()
passe()
T('un second passage ne change rien', photos() == m)
co(settings=dict(nomFormat='', nomTout=0, nomRetour=7))
passe()
q = photos()
T('noms d’origine remis', all(q.get(k) == v for k, v in avant.items()) and tel in B.corrections()['favs'], [k for k in avant if k not in q])
for k in ('IMG_0017 bis.jpg', 'IMG_0017.mov'):
    os.unlink(R + '/photo/2021/2021-02 Vacances/' + k)
passe()

# Contrôle intime avant l'import
A = analyse.Analyse()
s0 = os.stat(R + '/homes/proprio/Photos/MobileBackup/iPhone/2024/06/IMG_2000.jpg')
A.J['intime'].met('/homes/proprio/Photos/MobileBackup/iPhone/2024/06/IMG_2000.jpg', B.sig(s0) + '|image', [.9, 0, ''])
import syphotos
pa = syphotos.Passage({**B.config(), 'analyse': 1})
pa.N = {k: 1 for k in ('/homes/proprio/Photos/MobileBackup/iPhone/2024/06/IMG_2000.jpg', '/homes/proprio/Photos/MobileBackup/iPhone/2024/06/IMG_2001.jpg')}
f = pa.attend(A, {'intime': 'image'})
T('signalée ou pas encore contrôlée : pas importée', all(f(k) for k in pa.N))
pa.co = dict(reviews={k: 'ok' for k in pa.N})
T('« Pas intime » : libérée', not any(pa.attend(A, {'intime': 'image'})(k) for k in pa.N))

# Famille
priv, tri = '/photo/2021/noire.jpg', '/photo/2021/floue.jpg'
A = analyse.Analyse()
A.J['intime'].met(tri, 'x|image', [.9, .1, ''])
A.flush()
co(reviews={priv: 'private'}, partage={'zoe': dict(m='tout')}, settings=dict(rangePrive=0))
passe()
T('choix fait, pas de feu vert : fermé', not os.path.exists(R + '/homes/zoe/SyPhotos/index.json'))
co(settings=dict(partageOk=1))
passe()
Z = R + '/homes/zoe/SyPhotos'
T('ouvert après le feu vert', os.path.exists(Z + '/index.json'))
v = cles(Z)
T('ni privée ni signalée', priv not in v and tri not in v and len(v) == n0 + 2, len(v))
T('copies fidèles', sum(len(F) for _, _, F in os.walk(Z + '/Photos')) == len(v))
T('rien d’indiscret dans ses données', not {'reviews', 'settings', 'partage', 'trash'} & set(J('corrections.json', Z)))
T('l’autre compte reste fermé', not os.path.exists(R + '/homes/leo/SyPhotos'))
sien = next(i[4] for i in J('index.json')['items'] if len(i) > 5)
autre = '/photo/2018/sans date.jpg'
B.ecrit('moi.json', dict(trash={sien: 1, autre: 1}), Z)
passe()
T('un proche jette seulement ses photos', not os.path.exists(R + sien) and os.path.exists(R + autre) and sien in B.corrections()['trash'])
B.ecrit('moi.json', dict(trash={}), Z)
passe()
T('et peut les reprendre', os.path.exists(R + sien) and sien not in B.corrections()['trash'])
B.ecrit('moi.json', dict(priv={sien: dict(p='x'), autre: dict(p='x')}), Z)
passe()
T('un proche garde sa photo privée', not os.path.exists(R + sien) and os.path.exists(R + autre) and len(os.listdir(Z + '/Photos privées')) == 1 and sien not in cles() and sien not in cles(Z))
T('le propriétaire ne la voit plus nulle part', sien not in json.dumps(J('private.json')))
B.ecrit('moi.json', dict(priv={sien: 0}), Z)
passe()
T('et la remet en commun', os.path.exists(R + sien))
co(settings=dict(partageOk=0))
passe()
T('accès refermé : données retirées', not os.path.exists(Z + '/index.json') and not os.path.exists(Z + '/Photos'))
T('sauvegarde quotidienne', os.path.exists(f"{D}/sauvegardes/{time.strftime('%Y-%m-%d')}.json"))
T('surveillance écrite', len(J('ia/sante.json')['points']) >= 4)
print(ok, 'réussis,', len(ko), 'en échec', ko)
if not ko:
    shutil.rmtree(R)
sys.exit(bool(ko))
