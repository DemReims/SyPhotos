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
# Photos privées partagées une à une
recu = lambda h: [e[0] for e in J('prives-recus.json', h)['l']] if os.path.exists(h + '/prives-recus.json') else []
poses = lambda h: sorted(os.path.relpath(d + '/' + f, h + '/Partagé avec moi') for d, _, F in os.walk(h + '/Partagé avec moi') for f in F)
co(prete={priv: ['zoe']})
passe()
T('partage de privées coupé au départ', not recu(Z) and not poses(Z) and 'pretables' not in J('corrections.json', Z))
co(settings=dict(pretPriv=1))
passe()
p = Z + '/Partagé avec moi/proprio/2021/noire.jpg'
T('la photo choisie, et elle seule', recu(Z) == [priv] and poses(Z) == ['proprio/2021/noire.jpg'] and open(p, 'rb').read() == open(R + priv, 'rb').read(), (recu(Z), poses(Z)))
T('jamais dans la photothèque du proche', priv not in cles(Z) and 'noire' not in json.dumps([J(n, Z) for n in ('index.json', 'corrections.json', 'recents.json')]) and J('corrections.json', Z)['pretables'] == ['proprio'])
i0 = os.stat(p).st_ino
passe()
T('second passage : rien de refait', os.stat(p).st_ino == i0)
co(prete={priv: ['leo', 'inconnu', '../x', 'zoe'], autre: ['zoe']})
passe()
T('refusé : compte fermé, inconnu, photo non privée', recu(Z) == [priv] and not os.path.exists(R + '/homes/leo/SyPhotos') and not os.path.exists(R + '/homes/inconnu'))
co(settings=dict(rangePrive=1))
passe()
T('photo sortie du dossier commun : toujours partagée', not os.path.exists(R + priv) and recu(Z) == [priv] and os.path.exists(p))
co(settings=dict(rangePrive=0), reviews={priv: 'ok'})
passe()
T('remise en commun : copie retirée', recu(Z) == [] and poses(Z) == [] and not os.path.exists(Z + '/Partagé avec moi'))
co(reviews={priv: 'private', sien: 'private'}, prete={priv: ['zoe'], sien: ['leo'], autre: None}, partage={'leo': dict(m='tout')})
passe()
K = R + '/homes/leo/SyPhotos'
T('la photo d’un proche n’est pas partagée plus loin', recu(K) == [] and next(i[5] for i in J('index.json')['items'] if i[4] == sien) == ['zoe'], recu(K))
co(settings=dict(rangePrive=1))
passe()
T('et l’app sait à qui elle est, même rangée à part', recu(K) == [] and J('private.json')['de'].get(sien) == 'zoe', J('private.json')['de'])
co(prete={sien: ['zoe']})
passe()
T('mais peut lui être montrée', set(recu(Z)) == {priv, sien}, recu(Z))
co(reviews={sien: 'ok'}, prete={sien: None}, settings=dict(rangePrive=0))
passe()
B.ecrit('moi.json', dict(priv={sien: dict(p='x')}, prete={sien: ['leo', 'proprio'], priv: ['leo'], autre: ['leo']}), Z)
passe()
passe()
T('un proche partage la sienne, pas celles des autres', recu(K) == [sien] and recu(D) == [sien], (recu(K), recu(D)))
open(Z + '/moi.json', 'w').write('{"priv":')
co(prete={priv: None})
passe()
T('réponse illisible : ses partages ne bougent pas, les autres s’arrêtent', recu(K) == [sien] and recu(Z) == [], (recu(K), recu(Z)))
perso = K + '/Partagé avec moi/à moi.txt'
open(perso, 'w').write('z')
B.ecrit('moi.json', dict(priv={sien: dict(p='x')}, prete={sien: ['leo', 'proprio']}), Z)
co(settings=dict(pretPriv=0))
passe()
T('réglage coupé : copies retirées, ses propres fichiers gardés', not recu(K) and not recu(D) and poses(K) == ['à moi.txt'] and not poses(D), (poses(K), poses(D)))
co(settings=dict(pretPriv=1), prete={priv: ['zoe']})
passe()
T('réglage remis : choix gardés', recu(K) == [sien] and recu(Z) == [priv])
co(partage={'zoe': dict(m='lui', p='x'), 'leo': None})
passe()
T('accès réduit ou fermé : tout est retiré', not recu(Z) and not poses(Z) and not recu(K) and recu(D) == [], (recu(Z), recu(K), recu(D)))
co(partage={'zoe': dict(m='tout')}, settings=dict(pretPriv=0), prete={priv: None}, reviews={priv: 'ok'})
passe()
B.ecrit('moi.json', dict(priv={sien: 0}), Z)
passe()
T('tout revenu comme avant', os.path.exists(R + sien) and os.path.exists(R + priv))
# Mises à jour : un faux GitHub, un vrai paquet construit ici
import hashlib, io, tarfile, threading, http.server, maj


def paquet(v, nom='SyPhotos', dsm_='7.2-64570', abime=0):
    b, corps = io.BytesIO(), b'contenu'
    with tarfile.open(fileobj=b, mode='w') as t:
        for f, d in (('INFO', f'package="{nom}"\nversion="{v}"\nos_min_ver="{dsm_}"\nchecksum="{hashlib.md5(corps).hexdigest()}"\n'.encode()), ('package.tgz', corps + b'x' * abime)):
            i = tarfile.TarInfo(f)
            i.size = len(d)
            t.addfile(i, io.BytesIO(d))
    return b.getvalue()


SERT, VUS = {}, []


class Hub(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a):
        pass

    def do_GET(s):
        VUS.append(s.path)
        b = SERT.get(s.path)
        s.send_response(200 if b is not None else 404)
        s.end_headers()
        s.wfile.write(b or b'')


hub = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Hub)
threading.Thread(target=hub.serve_forever, daemon=True).start()
H_ = f'http://127.0.0.1:{hub.server_address[1]}/'
maj.ADR, maj.LIENS, maj.installee = H_ + 'liste', H_ + 'd/', lambda: '0.9.0-0009'


def sortie(v, b, **k):
    c, n = v.split('-')[0], f'SyPhotos-{v}.spk'
    SERT[f'/d/v{c}/{n}'] = b
    return {**dict(tag_name='v' + c, draft=False, published_at='2027-01-05T10:00:00Z', body='Intro\n\n- **Un** `deux`\n- trois\n\n### Installer\n- non', assets=[dict(name='SyPhotosTV.apk', digest='sha256:' + 'a' * 64, size=5, browser_download_url=H_ + 'x'), dict(name=n, size=len(b), digest='sha256:' + hashlib.sha256(b).hexdigest(), browser_download_url=f'{H_}d/v{c}/{n}')]), **k}


def cherche(*L, **r):
    SERT['/liste'] = json.dumps(L).encode()
    VUS.clear()
    if not r.pop('garde', 0):
        B.ecrit('ia/maj.json', {**B.lit('ia/maj.json', {}), 't': 0})
    maj.main({**B.reglages({}), **r})
    return B.lit('ia/maj.json', {})


pret_ = lambda: sorted(os.listdir(D + '/maj')) if os.path.isdir(D + '/maj') else []
m9, m10 = sortie('0.9.0-0009', paquet('0.9.0-0009')), sortie('0.10.0-0010', paquet('0.10.0-0010'))
e = cherche(m9)
T('déjà à jour : rien de préparé', 'n' not in e and not pret_() and e['v'] == '0.9.0-0009', e)
e = cherche(m9, m10, sortie('0.11.0-0011', paquet('0.11.0-0011'), draft=True))
T('la plus récente publiée est prête', e.get('n') == '0.10.0-0010' and e.get('f') == 'maj/SyPhotos-0.10.0-0010.spk' and pret_() == ['SyPhotos-0.10.0-0010.spk'] and 'err' not in e, e)
T('nouveautés en texte simple', e['notes'] == ['Un deux', 'trois'] and e['date'] == '2027-01-05', e['notes'])
cherche(m10, garde=1)
T('une recherche par jour', not VUS, VUS)
cherche(m10, garde=1, majGo=5)
T('sauf demande, sans retélécharger', VUS == ['/liste'], VUS)
e = cherche()
T('version retirée : paquet effacé', 'n' not in e and not pret_())
faux = json.loads(json.dumps(m10))
faux['assets'][1]['digest'] = 'sha256:' + '0' * 64
e = cherche(faux)
T('empreinte différente : refusé', e.get('n') and 'f' not in e and 'empreinte' in e['err'] and not pret_(), e)
for nom_, x_ in (('autre paquet', paquet('0.10.0-0010', 'Autre')), ('autre version', paquet('9.9.9-0001')), ('contenu abîmé', paquet('0.10.0-0010', abime=3))):
    e = cherche(sortie('0.10.0-0010', x_))
    T(nom_ + ' : refusé', 'f' not in e and e.get('err') and not pret_(), e)
ail = json.loads(json.dumps(m10))
ail['assets'][1]['browser_download_url'] = 'https://exemple.fr/SyPhotos-0.10.0-0010.spk'
T('adresse étrangère au projet : ignorée', 'n' not in cherche(ail) and len(VUS) == 1)
maj.dsm = lambda: (7, 2, 72806)
e = cherche(sortie('0.10.0-0010', paquet('0.10.0-0010', dsm_='7.3-80000')))
T('DSM trop ancien : signalé', e.get('dsm') == '7.3-80000' and e.get('f'), e)
e = cherche(sortie('0.10.0-0010', paquet('0.10.0-0010')))
T('DSM suffisant', e.get('f') and 'dsm' not in e, e)
SERT.clear()
B.ecrit('ia/maj.json', {**e, 't': 0})
maj.main(B.reglages({}))
e = J('ia/maj.json')
T('sans réseau : ce qui était prêt reste proposé', e.get('err') and e.get('n') == '0.10.0-0010' and pret_(), e)
cherche(maj=0)
T('réglage coupé : rien cherché, rien gardé', not VUS and not pret_() and not os.path.exists(D + '/ia/maj.json'))
hub.shutdown()
# Fichiers de téléphone : arrivés en entier ?
import struct
bx = lambda t, b: struct.pack('>I4s', 8 + len(b), t) + b
HE, MO, t1, E1 = bx(b'ftyp', b'heic') + bx(b'meta', b'm' * 99) + bx(b'mdat', b'z' * 5000), bx(b'ftyp', b'qt  ') + bx(b'mdat', b'z' * 9000) + bx(b'moov', b'm' * 200), time.time(), tempfile.mkdtemp(prefix='syphotos-')


def pose(n, b, age):
    open(E1 + '/' + n, 'wb').write(b)
    return E1 + '/' + n, t1 - age


mu = lambda *L: {os.path.basename(q) for q in fichiers.mures(dict(pose(*x) for x in L))}
en = lambda n, b: fichiers.entier(pose(n, b, 0)[0])
T('entier : oui, coupé, inconnu', en('a.heic', HE) is True and en('a.heic', HE[:-900]) is False and en('a.mov', MO[:-208]) is False and en('a.mov', MO) is True and en('a.jpg', b'\xff\xd8abc\xff\xd9') is True and en('a.png', b'abc') is None)
T('une minute si complète, sinon cinq', mu(('b.heic', HE, 70)) == {'b.heic'} and not mu(('b.heic', HE, 50)) and not mu(('b.mov', MO[:-50], 120)) and mu(('b.mov', MO[:-50], 310)) == {'b.mov'})
T('Live Photo : photo et clip ensemble', not mu(('c.heic', HE, 200), ('c.mov', MO[:-50], 120)) and mu(('c.heic', HE, 200), ('c.mov', MO, 120)) == {'c.heic', 'c.mov'})
T('envoi en cours dans le dossier : attend', not mu(('d.heic', HE, 90), ('e.heic', HE, 5)) and mu(('d.heic', HE, 310), ('e.heic', HE, 5)) == {'d.heic'})
shutil.rmtree(E1)
co(settings=dict(partageOk=0))
passe()
T('accès refermé : données retirées', not os.path.exists(Z + '/index.json') and not os.path.exists(Z + '/Photos'))
T('sauvegarde quotidienne', os.path.exists(f"{D}/sauvegardes/{time.strftime('%Y-%m-%d')}.json"))
T('surveillance écrite', len(J('ia/sante.json')['points']) >= 4)
# Juge personnel : réponses et empreintes tirées au hasard
import numpy as np, juge, direct
T('livré vide', not os.path.exists(D + '/ia/juge.npz') and not [f for _, _, F in os.walk(ICI + '/..') for f in F if f.startswith('juge') and not f.endswith(('.py', '.pyc'))])
A, C = analyse.Analyse(), 'nudenet+image'
rs = np.random.default_rng(1)


def fausse(n, privee, note):
    k = f'/photo/2023/j{n}.jpg'
    e = rs.normal(size=768)
    e[:9] += 40 * privee
    A.J['objets'].met(k, 'x|o', A.vec('objets', 768).met(e / np.linalg.norm(e)))
    A.J['intime'].met(k, 'x|' + C, note)
    return k


rep = {fausse(n, n < 80, [.15 + rs.random() * .7, rs.random() * .5, '']): 'private' if n < 80 else 'ok' for n in range(300)}
neuve, vraie, forte, limite = fausse(900, 0, [.6, .25, '']), fausse(901, 1, [.6, .25, '']), fausse(902, 0, [.95, .7, '']), fausse(903, 1, [.14, .1, ''])
A.flush()
dates_ = {k: f'2023-01-{n % 28 + 1:02}T10:00:00' for n, k in enumerate(rep)}
ix0 = J('index.json')
lit0 = B.lit
B.lit = lambda n, *a: dict(items=[[k, d, 1, 1, k] for k, d in dates_.items()]) if n == 'index.json' else lit0(n, *a)
r = B.reglages({})
peu = dict(list(rep.items())[:59] + list(rep.items())[80:])
T('moins de 60 photos privées : la règle habituelle', not juge.apprend(A, dict(reviews=peu), C) and juge.avis(A, r) is None and analyse.signalee(A, neuve, r))
T('apprend ensuite', juge.apprend(A, dict(reviews=rep), C) and J('ia/juge-etat.json')['actif'] == 1)
T('pas deux fois pour rien', not juge.apprend(A, dict(reviews=rep), C))
B.lit = lit0
A.juge = juge.avis(A, r)
T('fausse alerte habituelle écartée', not analyse.signalee(A, neuve, r))
T('photo ressemblant aux privées arrêtée', analyse.signalee(A, vraie, r))
T('très suspecte toujours arrêtée', analyse.signalee(A, forte, r))
T('cas limite rattrapé', analyse.signalee(A, limite, r))
T('réglage coupé : pas de juge', juge.avis(A, {**r, 'iaJuge': 0}) is None)
E = J('ia/juge-etat.json')['essai']
T('essai : aucune privée perdue au niveau élevé', E['high']['privees'] == E['high']['privees_apres'] and E['high']['apres'] < E['high']['avant'], E)
k1 = '/photo/2021/2021-02 Vacances/IMG_0017.jpg'
e = rs.normal(size=768)
A.J['objets'].met(k1, 'x|o', A.vec('objets', 768).met(e / np.linalg.norm(e)))
A.J['intime'].met(k1, 'x|' + C, [.6, .25, ''])
ix = {i[4]: i for i in J('index.json')['items']}
analyse.publie(A, {k: (i[0], i[3], 0, R + k) for k, i in ix.items()}, B.config(), r, {})
i1 = next(i for i in J('private.json')['items'] if i[0] == k1)
T('fausse alerte marquée 0', i1[8:] == [0], i1)
cf = B.config()
c0 = B.corrections()
T('famille : cachée tant que le propriétaire n’a pas répondu', k1 in famille.interdites(c0, cf) and k1 not in famille.interdites({**c0, 'settings': {**c0.get('settings', {}), 'jugeFamille': 1}}, cf))
open(D + '/ia/juge.npz', 'wb').write(b'abime')
T('fichier du juge abîmé : règle habituelle', juge.avis(A, r) is None)
os.unlink(D + '/ia/juge.npz')
os.unlink(D + '/ia/juge-etat.json')
A.J['intime'].ote(k1)
for k in (*rep, neuve, vraie, forte, limite):
    A.J['intime'].ote(k)
    A.J['objets'].ote(k)
A.flush()

# Nouveautés
passe()
d0 = '/homes/proprio/Photos/A trier/direct.jpg'
os.makedirs(os.path.dirname(R + d0), exist_ok=True)
shutil.copy2(R + '/photo/2020/2020-01 Vacances/IMG_0008.jpg', R + d0)
open(R + d0, 'ab').write(b'direct')
n = J('recents.json')['n']
passe()
T('dépôt sans réponse : rien de neuf', J('recents.json')['n'] == n)
co(reviews={d0: 'ok'})
passe()
Q = J('recents.json')
nk = [i[4] for l in Q['l'] if l['n'] > n for i in l.get('p') or []]
T('nouveauté annoncée, dépôt noté comme rangé', len(nk) == 1 and 'direct' in nk[0] and d0 in Q['depots'] and d0 in J('index.json')['depots'], (nk, Q['depots']))
co(settings=dict(rangePrive=1), reviews={nk[0]: 'private'})
passe()
Q = J('recents.json')
T('puis retirée partout si gardée privée', nk[0] in Q['l'][-1]['m'] and not any(i[4] == nk[0] for l in Q['l'] for i in l.get('p') or []))
co(settings=dict(rangePrive=0), reviews={nk[0]: None})
passe()
d1 = '/homes/proprio/Photos/A trier/secret.jpg'
shutil.copy2(R + '/photo/2020/2020-01 Vacances/IMG_0008.jpg', R + d1)
open(R + d1, 'ab').write(b'secret')
co(reviews={d1: 'private'})
passe()
Q = J('private.json')
T('dépôt gardé privé : dans Privées, pas dans la photothèque', Q['ou'].get(d1) == '/home/Photos/A trier/secret.jpg' and d1 not in cles() and not any('secret' in k for k in cles()))

# Cacher à quelqu’un, et albums des proches
co(settings=dict(partageOk=1), partage={'zoe': dict(m='tout'), 'leo': dict(m='tout')})
passe()
Z, Y = R + '/homes/zoe/SyPhotos', R + '/homes/leo/SyPhotos'
sien = next(i[4] for i in J('index.json')['items'] if len(i) > 5 and 'zoe' in i[5] and i[4] in cles(Z))
c1, c2 = sorted(k for k in cles(Z) if '/2019/' in k)[:2]
co(cache={c1: ['zoe'], sien: ['zoe']}, albums={'m1': dict(n='À moi', t=1, p={c1: 1, c2: 1}, u=['zoe'])})
passe()
T('photo cachée : absente partout, même de l’album', c1 not in cles(Z) and not any(c1 in open(Z + '/' + f, encoding='utf8').read() for f in os.listdir(Z) if f.endswith('.json') and f != 'recents.json') and not any(i[4] == c1 for l in J('recents.json', Z)['l'] for i in l.get('p') or []) and c1 in cles(Y))
T('sa copie est retirée', sum(len(F) for _, _, F in os.walk(Z + '/Photos')) == len(cles(Z)))
T('ses propres photos ne peuvent pas lui être cachées', sien in cles(Z))
c = J('corrections.json', Z)
T('membres et droit d’ajouter', c['membres'] == ['proprio', 'leo'] and c['ajout'] == 1 and 'cache' not in c, c.get('membres'))
T('nouveautés du proche : la photo cachée est retirée', c1 in J('recents.json', Z)['l'][-1]['m'])
B.ecrit('moi.json', dict(albums={'k1': dict(n='Pour vous', t=5, p={sien: 1, c1: 1, '/photo/zz.jpg': 1}, u=['proprio', 'leo', 'inconnu']), 'x:y': dict(n='Piège', p={sien: 1}, u=['proprio'])}), Z)
passe()
a = B.corrections()['albums']
T('album d’un proche : ce qu’il voit, vers des comptes ouverts', a.get('zoe:k1', {}).get('p') == {sien: 1} and a['zoe:k1']['u'] == ['leo', 'proprio'] and a['m1']['n'] == 'À moi' and len(a) == 2, a)
T('reçu par l’autre proche', J('corrections.json', Y)['albums'].get('zoe:k1', {}).get('par') == 'zoe')
B.ecrit('moi.json', {}, Z)
passe()
T('retiré chez lui : retiré partout', list(B.corrections()['albums']) == ['m1'] and not J('corrections.json', Y)['albums'])
# Télévision
T('télé : rien tant que l’option est coupée', not os.path.exists(D + '/tv.json') and not os.path.exists(Z + '/tv.json'))
co(settings=dict(partageOk=1, tele=1), favs={c2: 1}, names={**(B.corrections().get('names') or {})})
passe()
plein = lambda d: {x[0] if x[0][0] == '/' else J('tv.json', d)['root'] + x[0] for x in J('tv.json', d)['p']}
tv, mal = plein(D), famille.interdites(B.corrections(), cf)
T('télé : liste écrite pour le propriétaire et le proche', len(tv) > 10 and os.path.exists(Z + '/tv.json'), len(tv))
T('télé : ni privée, ni à vérifier, ni espace personnel', mal and not tv & mal and not any(k.startswith('/homes/') for k in tv) and tv <= cles())
T('télé : une photo cachée à un proche n’y est jamais', c1 in cles() and c1 not in tv and c1 not in plein(Z))
v = J('tv.json', D)
T('télé : favori et album du propriétaire', c2 in [v['root'] + v['p'][k][0] for k in v['fav']] and any(n == 'À moi' and len(s) == 1 for n, s in v['mes']), [v['fav'], v['mes'], c2])
T('télé : du plus récent au plus ancien', [x[1] for x in v['p']] == sorted((x[1] for x in v['p']), reverse=True))
T('télé : la Live Photo ne compte qu’une fois', len({B.tronc(k) for k in tv}) == len(tv))
co(reviews={**B.corrections().get('reviews', {}), c2: 'private'})
passe()
T('télé : rendue privée, retirée', c2 not in plein(D) and c2 not in plein(Z))
import tele
vrai_pret, avant_tv = famille.pret, plein(D)
famille.pret = lambda *a: False
ix0 = J('index.json')
B.ecrit('index.json', {**ix0, 'items': ix0['items'] + [['2030/neuve.jpg', '2030-01-01T10:00:00', 1, 9, '/photo/2030/neuve.jpg']]})
tele.main(cf)
T('télé : une photo pas encore contrôlée attend', plein(D) == avant_tv)
famille.pret = vrai_pret
tele.main(cf)
T('télé : puis elle arrive', plein(D) == avant_tv | {'/photo/2030/neuve.jpg'})
B.ecrit('index.json', ix0)
B.ecrit('ecrans.json', dict(v=1), Z)
co(settings=dict(partageOk=1, tele=0), reviews={k: x for k, x in B.corrections()['reviews'].items() if k != c2})
passe()
T('télé : coupée, plus rien', not any(os.path.exists(d + '/' + n) for d in (D, Z) for n in ('tv.json', 'ecrans.json')))
co(partage={'leo': dict(m='')})
passe()
T('refermé : plus aucune donnée, ni nouveautés', not os.path.exists(Y + '/index.json') and not os.path.exists(Y + '/recents.json'))

# Veille
vrai, plus = time.time, [0]
time.time = lambda: vrai() + plus[0]
w = direct.Veille(cf)
T('veille : rien au départ', not w.tour())
co(favs={c2: 1})
T('veille : un favori ne lance rien', not w.tour())
co(cache={c2: ['zoe']})
w.tour()
T('veille : attend la fin d’une série', not w.tour())
plus[0] = 11
T('veille : photo cachée, passage lancé', w.tour())
w.a, plus[0] = 0, 12
T('veille : puis calme', not w.tour())
open(D + '/corrections.json', 'r+').write('{')
T('veille : écriture en cours, attend', not w.tour())
time.time = vrai
B.ecrit('corrections.json', {k: v for k, v in c0.items()})
v = open(D + '/ia/verrou', 'w')
import fcntl
fcntl.flock(v, fcntl.LOCK_EX)
T('passage déjà en cours : signalé', direct.passage() == 3)
v.close()
T('passage court', direct.passage() == 0)

print(ok, 'réussis,', len(ko), 'en échec', ko)
if not ko:
    shutil.rmtree(R)
sys.exit(bool(ko))
