"""Partage par lien : ce qui sort, chiffrement, demandes, retraits, puis attaques simulées contre le petit serveur. Faux NAS, images fabriquées.
   python3 tests/test_liens.py   (demande opencv, numpy, ffmpeg, et « cryptography » dans /usr/bin/python3)"""
import base64, hashlib, http.client, json, os, shutil, socket, struct, subprocess as S, sys, tempfile, threading, time

ICI = os.path.dirname(os.path.abspath(__file__))
R = tempfile.mkdtemp(prefix='syphotos-')
PUB, PORT = R + '/pub', 28797
os.environ.update(SYPHOTOS_RACINE=R, SYPHOTOS_COMPTE='camille', SYPHOTOS_SANS_BTRFS='1', SYPHOTOS_LIENS=PUB, SYPHOTOS_PORT=str(PORT), SYPHOTOS_TOUR='.2')
sys.path[:0] = [ICI + '/../moteur', ICI + '/../partage']
import cv2, numpy as np
import base as B, famille, films, inventaire, liens as K, sauve, serveur

B.outil = lambda: True   # les bibliothèques de cet ordinateur suffisent
K.PY = R + '/python'     # sans « -I » : hors d'un NAS, « cryptography » est souvent installé pour le compte seulement
open(K.PY, 'w').write('#!/bin/sh\nshift\nexec /usr/bin/python3 "$@"\n')
os.chmod(K.PY, 0o755)
ok, ko = 0, []


def T(nom, c, x=''):
    global ok
    ok += bool(c)
    print('ok   ' if c else 'ÉCHEC', nom, '' if c else x)
    if not c:
        ko.append(nom)


GPS = b'Exif\0\0GPSFAUX49.25 telephone de Camille'


def img(i, w=2600, h=1700):
    a = np.zeros((h, w, 3), np.uint8)
    a[:] = (40 + i * 25, 160 - i * 15, 200)
    cv2.circle(a, (w // 2, h // 3), 300, (230, 240, 255), -1)
    j, p = cv2.imencode('.jpg', a)[1].tobytes(), b'ICC_PROFILE\0\1\1' + b'P' * 200
    return j[:2] + b'\xff\xe1' + struct.pack('>H', len(GPS) + 2) + GPS + b'\xff\xe2' + struct.pack('>H', len(p) + 2) + p + j[2:]


D = R + '/homes/camille/SyPhotos'
for d in (R + '/photo/2020', R + '/homes/zoe', D + '/ia', R + '/homes/camille/Photos'):
    os.makedirs(d)
ix, NOMS = [], ['ph1', 'ph2', 'ph3', 'ph4', 'cache', 'prive', 'jete', 'doute']
ajoute = lambda n, b: (open(f'{R}/photo/2020/{n}', 'wb').write(b), ix.append([f'2020/{n}', '2020-01-02T10:00:00', 1, 9, f'/photo/2020/{n}']))
for n, k in enumerate(NOMS):
    ajoute(k + '.jpg', img(n, *((1700, 2600) if n == 1 else (2600, 1700))))
ajoute('faux.jpg', b'pas une image')
S.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=s=640x360:d=2', '-f', 'lavfi', '-i', 'sine=d=2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-metadata', 'location=+49.2500+004.0300/', '-metadata', 'creation_time=2020-01-02T10:00:00Z', '-metadata', 'comment=GPSFAUX', R + '/film.mp4'], check=True)
ajoute('film.mp4', open(R + '/film.mp4', 'rb').read())
open(R + '/homes/camille/Photos/perso.jpg', 'wb').write(img(3))
ix.append(['perso.jpg', '2020-01-02T10:00:00', 1, 9, '/homes/camille/Photos/perso.jpg'])
CF = dict(v=1, proprietaire='camille', dossiers=['/photo'], comptes=['zoe'], analyse=0)
B.ecrit('config.json', CF)
B.ecrit('index.json', dict(root='/photo/', items=ix, total=len(ix)))
B.ecrit('private.json', dict(items=[['/photo/2020/doute.jpg', .9, .9, 0]]))
b64s = lambda b: base64.b64encode(b).decode()
t0 = int(time.time() * 1000)


def lien(m, **k):
    l = dict(n='Week-end d’été', de='Camille', t=t0, f=t0 + 7 * 86400000, q=0, m=m, k=b64s(os.urandom(32)), p={i[4]: 1 for i in ix})
    if m == 'ph':
        l.update(q=1, w='abeille balcon citron dauphin etoile fraise', s=K.b64(os.urandom(16)), cle=dict(s='S', v='V', c='C'))
    return {**l, **k}


AP, PH, Z = K.b64(b'a' * 16), K.b64(b'b' * 16), 'Z' * 22
L = {AP: lien('ap'), PH: lien('ph')}
CO = dict(liens=L, settings={}, trash={'/photo/2020/jete.jpg': dict(f='x', p='x', t=1)}, reviews={'/photo/2020/prive.jpg': 'private'}, cache={'/photo/2020/cache.jpg': ['zoe']}, partage={})


def va(**k):
    CO.update(k)
    B.ecrit('corrections.json', CO)
    K.main()
    return (B.lit(K.ETAT) or dict(l={}))['l']


def lit(i, n, cle=None):
    c = "import sys,base64,struct;sys.path.insert(0,sys.argv[1]);import chiffre as Q;b=open(sys.argv[2],'rb').read();a=Q.AESGCM(Q.derive(base64.b64decode(sys.argv[3]),b[:16],sys.argv[4]));o=16;n=0;r=b''\nwhile o<len(b):\n e=o+Q.BLOC+16;r+=a.decrypt(struct.pack('>QI',n,int(e>=len(b))),b[o:e],sys.argv[4].encode());o=e;n+=1\nsys.stdout.buffer.write(r)"
    r = S.run([K.PY, '-I', '-B', '-c', c, B.ICI, f'{PUB}/{i}/{n}', cle or L[i]['k'], n], capture_output=True)
    return r.stdout if r.returncode == 0 else None


J = lambda p: json.load(open(p))
fichiers = lambda: [d + '/' + f for d, _, F in os.walk(PUB) for f in F]

# ---------- moteur
os.makedirs(PUB)
va()
T('option coupée : rien ne sort', not os.listdir(PUB) and not os.path.exists(D + '/' + K.ETAT))
r0 = K.repond
K.repond = lambda: ''
E = va(settings=dict(lienPub=1))
M = json.loads(lit(AP, 'm'))
T('cinq éléments prêts', E[AP]['fait'] == 5 and E[AP]['pret'], E)
T('gardés chez soi : caché, privé, corbeille, à vérifier, espace personnel', E[AP]['hors'] == 5, E[AP])
T('illisible signalé, sans blocage', E[AP]['rate'] == 1, E[AP])
T('titre et cinq lignes', M['t'] == 'Week-end d’été' and len(M['l']) == 5, M)
T('partie publique minimale', set(J(f'{PUB}/{AP}/i.json')) == {'v', 'm', 'de', 'f'} and set(J(f'{PUB}/{PH}/i.json')) == {'v', 'm', 'de', 'f', 'cle'})
tout = b''.join(open(f, 'rb').read() for f in fichiers())
T('rien de lisible dans le dossier public', not any(x.encode() in tout for x in ('GPSFAUX', 'telephone', 'Week-end', '2020/ph1', 'homes/camille/Photos/perso', L[AP]['k'], L[PH]['k'], L[PH]['w'], L[PH]['s'])))
v = [lit(AP, f'v{x[0]}') for x in M['l']]
ims = [cv2.imdecode(np.frombuffer(b, np.uint8), 1) for b, x in zip(v, M['l']) if not x[3]]
T('photos déchiffrées, 2 048 au plus', len(ims) == 4 and all(max(i.shape[:2]) == 2048 for i in ims))
T('debout gardée debout', sum(i.shape[0] > i.shape[1] for i in ims) == 1)
f = [b for b, x in zip(v, M['l']) if x[3]][0]
open(R + '/sortie.mp4', 'wb').write(f)
T('ni lieu, ni date, ni appareil dans les copies', not any(x in b for b in v for x in (b'GPSFAUX', b'telephone', b'+49.25', b'Exif', b'2020-01')) and 'creation_time' not in S.run(['ffprobe', '-v', 'error', '-show_format', '-show_streams', R + '/sortie.mp4'], capture_output=True, text=True).stdout)
T('couleurs gardées (profil)', all(b'ICC_PROFILE' in b for b, x in zip(v, M['l']) if not x[3]))
T('vidéo lisible', f[4:8] == b'ftyp' and films.lit(R + '/sortie.mp4')['son'] == 'aac')
T('taille d’origine', sorted(max(x[1:3]) for x in json.loads(lit(PH, 'm'))['l'] if not x[3]) == [2600] * 4)
T('mauvaise clé refusée', lit(AP, 'm', L[PH]['k']) is None)
n = M['l'][0][0]
q = f'{PUB}/{AP}/v{n}'
b = open(q, 'rb').read()
open(q, 'wb').write(b[:-40])
T('fichier coupé refusé', lit(AP, f'v{n}') is None)
open(q, 'wb').write(b[:99] + bytes([b[99] ^ 1]) + b[100:])
T('fichier modifié refusé', lit(AP, f'v{n}') is None)
open(q, 'wb').write(b)
i0 = os.stat(q).st_mtime_ns
va()
T('second passage : rien de refait', os.stat(q).st_mtime_ns == i0)
pk = b'\4' + os.urandom(64)
p64, r, d = K.b64(pk), K.b64(hashlib.sha256(pk).digest())[:22], f'{PUB}/{AP}/d/'
json.dump(dict(pk=p64, nom='Léo <b>x</b>', app='iPhone'), open(d + r + '.json', 'w'))
json.dump(dict(pk=p64, nom='Faux', app=''), open(d + 'A' * 22 + '.json', 'w'))
os.symlink('/etc/passwd', d + 'B' * 22 + '.json')
open(d + 'C' * 22 + '.json', 'w').write('x' * 9000)
os.mkfifo(d + 'D' * 22 + '.json')
E = va()
T('une seule demande valable, nom nettoyé', [x['r'] for x in E[AP]['dem']] == [r] and '<' not in E[AP]['dem'][0]['nom'], E[AP]['dem'])
w = K.Veille()
w.tour()
a = w.tour()
json.dump({}, open(d + 'E' * 22 + '.json', 'w'))
T('la veille voit une nouvelle demande', not a and w.tour() and not w.tour())
L[AP]['ok'] = {r: dict(e='E', c='C', nom='Léo', t=1), '../../x': dict(e='E', c='C')}
E = va()
T('accord posé, demande retirée', J(f'{PUB}/{AP}/r/{r}.json') == dict(e='E', c='C') and not E[AP]['dem'] and os.listdir(f'{PUB}/{AP}/r') == [r + '.json'])
L[AP]['ok'] = {}
va()
T('accord retiré', not os.listdir(f'{PUB}/{AP}/r'))
L[AP]['non'] = {r: 1}
va()
T('refus transmis', J(f'{PUB}/{AP}/r/{r}.json') == dict(non=1))
CO['reviews']['/photo/2020/ph1.jpg'] = 'private'
E = va()
T('devenue privée : quitte les liens', E[AP]['fait'] == 4 and len(json.loads(lit(AP, 'm'))['l']) == 4 and not os.path.exists(q))
CF['analyse'] = 1   # contrôle des photos intimes pas terminé
B.ecrit('config.json', CF)
L[Z] = lien('ap')
E = va()
T('contrôle en cours : rien de nouveau ne sort', E[Z]['fait'] == 0 and E[AP]['fait'] == 4 and B.lit(K.ETAT)['attend'] == 1 and not os.path.exists(f'{PUB}/{Z}/i.json'), E[Z])
CF['analyse'] = 0
B.ecrit('config.json', CF)
E = va()
T('contrôle fini : le lien se prépare', E[Z]['fait'] == 4 and E[Z]['pret'])
L[Z]['f'] = t0 + 200 * 86400000
L['../../../homes'], L['court'] = lien('ap'), lien('ap')
E = va()
T('identifiant ou durée anormale : ignoré, copies effacées', set(E) == {AP, PH} and not os.path.exists(f'{PUB}/{Z}'), list(E))
for k in ('../../../homes', 'court', Z):
    del L[k]
os.makedirs(PUB + '/' + Z)
open(PUB + '/garde.txt', 'w').write('x')
va()
T('dossier oublié effacé, le reste intact', not os.path.exists(PUB + '/' + Z) and os.path.exists(PUB + '/garde.txt'))
os.makedirs(R + '/cible')
os.symlink(R + '/cible', PUB + '/' + Z)
L[Z] = lien('ap')
B.ecrit('corrections.json', CO)
try:
    K.main()
    x = 0
except OSError:
    x = 1
T('dossier remplacé par un raccourci : refusé', x and not os.listdir(R + '/cible'))
os.unlink(PUB + '/' + Z)
del L[Z]
CO['partage'] = dict(zoe=dict(m='tout'))
B.ecrit('corrections.json', CO)
out, _ = famille.filtre(CO, B.config(), 'zoe', 'tout', None)
T('rien des liens chez les proches', 'liens' not in out['corrections.json'] and L[AP]['k'] not in json.dumps(out) and famille.controle({**out, 'corrections.json': {**out['corrections.json'], 'liens': {}}}, CO, B.config(), 'zoe', 'tout', None))
sauve.main()
T('aucune clé dans les sauvegardes', L[AP]['k'] not in ''.join(open(f'{D}/sauvegardes/{f}').read() for f in os.listdir(D + '/sauvegardes')))
inventaire.suit_reponses(CO, {'/photo/2020/ph2.jpg': '/photo/2020/renomme.jpg'})
T('photo renommée : le lien suit', '/photo/2020/renomme.jpg' in L[AP]['p'] and '/photo/2020/ph2.jpg' not in L[AP]['p'])
inventaire.suit_reponses(CO, {'/photo/2020/renomme.jpg': '/photo/2020/ph2.jpg'})
va()

# ---------- serveur, sur les mêmes fichiers
K.repond = r0
envoi = lambda: S.Popen([sys.executable, '-I', '-B', ICI + '/../partage/serveur.py'], env=os.environ, stdout=S.DEVNULL)


def rq(m, u, b=None, h={}):
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=10)
    c.putrequest(m, u)
    [c.putheader(k, v) for k, v in h.items()]
    if b is not None:
        c.putheader('Content-Length', str(len(b)))
    c.endheaders(b)
    r = c.getresponse()
    return r.status, r.read(), dict(r.getheaders())


def ecoute():
    try:
        socket.create_connection(('127.0.0.1', PORT), 1).close()
        return True
    except OSError:
        return False


def attend(f, n=40):
    for _ in range(n):
        if f():
            return True
        time.sleep(.1)
    return False


p = envoi()
try:
    T('il peut lire les photos : refuse d’écouter', attend(lambda: os.path.exists(PUB + '/refus.txt')) and not ecoute() and K.repond() == 'droits')
    K.ecrit(PUB + '/actif.json', dict(p=['/chemin/absent']))
    T('isolé et activé : écoute', attend(ecoute) and attend(lambda: K.repond() == ''))
    s, b, h = rq('GET', '/' + AP)
    T('page rendue, protections en place', s == 200 and "default-src 'none'" in h['Content-Security-Policy'] and h['Referrer-Policy'] == 'no-referrer' and h['Cache-Control'] == 'no-store' and 'noindex' in h['X-Robots-Tag'], h)
    T('lien inventé : même page', rq('GET', '/' + Z)[1] == b)
    a, c = rq('GET', f'/l/{Z}/i'), rq('GET', f'/l/{AP}/v999')
    T('inconnu : 404 identique partout', a[0] == c[0] == 404 and a[1] == c[1])
    T('fichier chiffré rendu entier', rq('GET', f'/l/{AP}/m')[1] == open(f'{PUB}/{AP}/m', 'rb').read())
    T('seul le test est ouvert à une autre adresse', 'Access-Control-Allow-Origin' in rq('GET', '/a/ok')[2] and 'Access-Control-Allow-Origin' not in rq('GET', f'/l/{AP}/i')[2])
    mal = ['/', '/..', '/../film.mp4', f'/l/{AP}/../../film.mp4', f'/l/{AP}/%2e%2e/%2e%2e/film.mp4', f'/l/{AP}/d/', f'/l/{AP}/d', f'/l/{AP}/r/', f'/l/{AP}/v0', f'/l/{AP}/v1.tmp', f'/l/{AP}/i.json', '/l//i', '/a/../serveur.py', '/a/serveur.py', '/serveur.py',
           f'/l/{AP}/i?x=1', '//etc/passwd', f'/l/{AP}/m%00', '/actif.json', '/pub', f'/l/{AP}//m', f'/l/{AP}/r/../i', '/l/..%2f..%2ffilm/i']
    x = [(u, rq('GET', u)[0]) for u in mal]
    T('chemins piégés : tous refusés', all(s == 404 for _, s in x), x)
    x = [rq(m, '/' + AP, b'')[0] for m in ('PUT', 'DELETE', 'PATCH', 'OPTIONS', 'TRACE')]
    T('autres méthodes refusées', all(s in (501, 404) for s in x), x)
    T('phrase : pas de demande d’appareil', rq('POST', f'/l/{PH}/d', b'{}')[0] == 404)
    for f in os.listdir(d):
        os.unlink(d + f)

    def cle():
        k = b'\4' + os.urandom(64)
        return K.b64(k), K.b64(hashlib.sha256(k).digest())[:22]
    dem = lambda k, ip='1.1.1.1', n='Léo': rq('POST', f'/l/{AP}/d', json.dumps(dict(pk=k, nom=n, app='x')).encode(), {'X-Forwarded-For': '6.6.6.6, ' + ip})[0]
    k, r = cle()
    T('demande notée', dem(k) == 200 and J(d + r + '.json')['pk'] == k)
    T('même demande : pas de doublon', dem(k) == 200 and len(os.listdir(d)) == 1)
    T('demande du serveur lue par le moteur', [x['r'] for x in K.demandes(AP)] == [r])
    x = [rq('POST', f'/l/{AP}/d', m)[0] for m in (b'', b'x', b'[]', b'{}', b'{"pk":5}', b'{"pk":"../../x"}', b'{"pk":"' + b'A' * 87 + b'"}', b'null', b'{"pk":"' + b'A' * 2000 + b'"}')]
    T('demandes malformées refusées', all(s in (400, 404) for s in x) and len(os.listdir(d)) == 1, x)
    x = [dem(cle()[0], '2.2.2.2') for _ in range(9)]
    T('six demandes par heure et par adresse', x.count(200) == 6 and x[-1] == 429, x)
    x = [dem(cle()[0], f'3.3.3.{n}') for n in range(12)]
    T('douze demandes en attente au plus par lien', len(os.listdir(d)) == 12 and 429 in x, x)
    V = serveur.visiteur
    T('visiteur : adresse du premier relais, jamais celle qu’il invente', V('6.6.6.6, 4.4.4.4, 192.168.1.9') == '4.4.4.4' and V('6.6.6.6, 4.4.4.4') == '4.4.4.4' and V('4.4.4.4, bidon') == 'local' and V('') == 'local' and V('192.168.1.7') == '192.168.1.7')
    T('visiteur IPv6 : tout son réseau compte ensemble', V('2a01:e0a:1:2::1') == V('2a01:e0a:1:2:ffff::9') != V('2a01:e0a:1:3::1'))
    T('réponse d’un appareil : 404 tant qu’elle n’existe pas', rq('GET', f'/l/{AP}/r/{r}')[0] == 404)
    i = J(f'{PUB}/{PH}/i.json')
    json.dump({**i, 'f': int(time.time() * 1000) - 1}, open(f'{PUB}/{PH}/i.json', 'w'))
    T('durée finie : fermé à la seconde, sans attendre le ménage', {rq('GET', f'/l/{PH}/{x}')[0] for x in ('i', 'm', 'v1', 'g1')} == {404})
    s = [socket.create_connection(('127.0.0.1', PORT)) for _ in range(120)]
    [x.send(b'GET / HTTP/1.1\r\n') for x in s]
    t = time.time()
    z = rq('GET', f'/l/{AP}/i')[0]
    T('120 connexions lentes : répond toujours', z == 200 and time.time() - t < 3, z)
    [x.close() for x in s]
    x = [rq('GET', f'/l/{AP}/i', None, {'X-Forwarded-For': f'7.7.{n % 200}.1, 9.9.9.9'})[0] for n in range(1505)]
    T('débit limité par adresse', x.count(200) == 1500 and x[-1] == 429 and rq('GET', f'/l/{AP}/i', None, {'X-Forwarded-For': '8.8.8.8'})[0] == 200, x.count(200))
    va(settings=dict(lienPub=0))
    T('option coupée : tout effacé, plus rien n’écoute', not [f for f in os.listdir(PUB) if K.ID.fullmatch(f)] and attend(lambda: not ecoute()) and p.poll() is None and not os.path.exists(PUB + '/actif.json'), os.listdir(PUB))
    o = socket.create_server(('127.0.0.1', PORT))
    K.ecrit(PUB + '/actif.json', dict(p=['/chemin/absent']))
    T('port déjà pris : signalé', attend(lambda: os.path.exists(PUB + '/refus.txt')) and K.repond() == 'port')
    o.close()
    T('port libéré : repart seul', attend(lambda: K.repond() == ''))
finally:
    p.kill()
K.repond = lambda: ''
va(settings=dict(lienPub=1))
L[PH]['f'] = int(time.time() * 1000) - 1
E = va()
T('durée finie : tout effacé', not os.path.exists(f'{PUB}/{PH}') and set(E) == {AP})
CO['liens'][AP] = dict(n='x', t=1, f=2, off=1)
E = va()
T('lien arrêté : tout effacé', not os.path.exists(f'{PUB}/{AP}') and not E)
T('photos d’origine intactes', all(GPS in open(f'{R}/photo/2020/{k}.jpg', 'rb').read() for k in NOMS))
T('aucune copie de travail oubliée', not [x for x in os.listdir(D + '/ia') if x.startswith('lien-')])
T('serveur absent : signalé', (setattr(K, 'repond', r0), setattr(K, 'ouvre', lambda *a: False), va(), B.lit(K.ETAT)['souci'])[-1] == 'serveur')

print(ok, 'réussis,', len(ko), 'en échec', ko)
if not ko:
    shutil.rmtree(R)
sys.exit(bool(ko))
