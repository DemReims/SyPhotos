"""Essai des vidéos pour la télévision, sur des mires fabriquées. python3 tests/test_films.py   (demande ffmpeg avec x264 et x265, cv2 et numpy)"""
import json, os, shutil, subprocess, sys, tempfile, time

ICI = os.path.dirname(os.path.abspath(__file__))
R = tempfile.mkdtemp(prefix='syphotos-')
os.environ.update(SYPHOTOS_RACINE=R, SYPHOTOS_COMPTE='proprio', SYPHOTOS_SANS_BTRFS='1')
sys.path[:0] = [ICI + '/../moteur']
P, Z = R + '/photo/2020/', R + '/homes/zoe/SyPhotos'
for d in (P, R + '/homes/proprio', Z):
    os.makedirs(d)
import base as B, famille, films, lecture, tele
D, ok, ko = B.data(), 0, []
B.outil = lambda: True


def T(n, c, x=''):
    global ok
    ok += bool(c)
    print('ok   ' if c else 'ÉCHEC', n, '' if c else x)
    c or ko.append(n)


def mire(o, taille, *a, d=4, debut=()):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'testsrc2=size={taille}:rate=30:duration={d}', '-f', 'lavfi', '-i', f'sine=duration={d}', *a, '-pix_fmt', 'yuv420p', o], check=True)


mire(R + '/h.mp4', '1920x1080', '-c:v', 'libx265', '-preset', 'ultrafast', '-tag:v', 'hvc1', '-x265-params', 'log-level=error', '-c:a', 'aac')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-display_rotation', '-90', '-i', R + '/h.mp4', '-c', 'copy', P + 'verticale.mov'], check=True)
mire(P + 'large.mp4', '640x360', '-c:v', 'libx264', '-c:a', 'aac')
mire(P + 'anam.mp4', '720x576', '-vf', 'setsar=64/45', '-c:v', 'libx264', '-c:a', 'aac')
mire(P + 'vieille.avi', '320x240', '-c:v', 'mpeg4', '-c:a', 'libmp3lame')
open(P + 'abimee.mov', 'wb').write(b'pas une video' * 99)
shutil.copy(P + 'large.mp4', P + 'cachee.mp4')
V = ['verticale.mov', 'large.mp4', 'anam.mp4', 'vieille.avi', 'abimee.mov', 'cachee.mp4']
K = {v: '/photo/2020/' + v for v in V}
ix = dict(root='/photo/', total=6, items=[['2020/' + v, f'2020-01-0{n + 1}T10:00:00', 1, os.path.getsize(P + v), K[v]] for n, v in enumerate(V)])
cf = {**B.CONFIG, 'proprietaire': 'proprio'}
CO = dict(settings=dict(tele=1), cache={K['cachee.mp4']: ['zoe']}, favs={K['anam.mp4']: 1})
B.ecrit('index.json', ix)
B.ecrit('people.json', dict(people=[], faces={}))
B.ecrit('corrections.json', CO)
for n, v in (('index.json', ix), ('people.json', dict(people=[], faces={})), ('corrections.json', {})):
    B.ecrit(n, v, Z)
avant = {v: (os.stat(P + v).st_mtime_ns, os.path.getsize(P + v)) for v in V}
F = lambda v: films.nom(K[v])
E = lambda: B.lit('ia/films-tv.json', {})
ls = lambda h=D: sorted(x for x in os.listdir(h + '/films-tv')) if os.path.isdir(h + '/films-tv') else []
tv = lambda h=D: {x[0].split('/')[-1]: x[3:] for x in B.lit('tv.json', None, h)['p']}

T('proportions lues sans outil', [lecture.forme(P + v) for v in V[:3]] == [.5625, 1.7778, 1.7778] and lecture.forme(P + V[4]) == 0, [lecture.forme(P + v) for v in V])
tele.main(cf)
films.main(120)
T('option coupée : proportions seulement, aucune copie', not ls() and E()[F('verticale.mov')][2] == .5625 and F('cachee.mp4') not in E(), E())
tele.main(cf)
T('la liste donne les proportions', tv()['verticale.mov'] == ['', .5625] and tv(Z)['large.mp4'] == ['', 1.7778], tv())
CO['settings']['teleFilms'] = 1
B.ecrit('corrections.json', CO)
films.main(0)
T('sans temps : rien de fait', not ls())
films.main(120)
e = E()
T('tournée, pixels non carrés et vieux format : prêtes', ls() == sorted(F(v) + '.mp4' for v in ('verticale.mov', 'anam.mp4', 'vieille.avi')), {v: e.get(F(v)) for v in V})
T('légère : laissée telle quelle ; abîmée : notée', e[F('large.mp4')][4] == '' and e[F('abimee.mov')][4] == 'x')
m = films.lit(f"{D}/films-tv/{F('verticale.mov')}.mp4")
T('image redressée, H.264, son gardé, durée juste', (m['w'], m['h'], m['rot'], m['codec'], m['son']) == (608, 1080, 0, 'h264', 'aac') and abs(m['d'] - 4) < .2, m)


def couleur(p, *x):   # lue par ffmpeg, qui respecte la norme annoncée
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-frames:v', '1', '-vf', 'scale=90:160:flags=area:in_color_matrix=bt709,format=rgb24', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE).stdout
    return [list(b[3 * (90 * y + 45):3 * (90 * y + 45) + 3]) for y in x]


Y = (20, 60, 100, 140)   # aplats brique, feuille, mer et peau, dans une vidéo tournée d'iPhone
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', ';'.join(f'color={c}:s=480x1080:d=1:r=30[{c}]' for c in ('0xB04030', '0x408050', '0x3050A0', '0xD8A890')) + ';[0xB04030][0x408050][0x3050A0][0xD8A890]hstack=4,format=gbrp,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx265', '-tag:v', 'hvc1', '-x265-params', 'log-level=error:colorprim=bt709:transfer=bt709:colormatrix=bt709', R + '/c.mp4'], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-display_rotation', '-90', '-i', R + '/c.mp4', '-c', 'copy', R + '/c.mov'], check=True)
films.convertit(R + '/c.mov', R + '/d.mp4', films.lit(R + '/c.mov'))
a, b = couleur(R + '/c.mov', *Y), couleur(R + '/d.mp4', *Y)
T('mêmes couleurs, dans le bon sens', abs(a[0][0] - 0xB0) < 5 and max(abs(p - q) for x, y in zip(a, b) for p, q in zip(x, y)) <= 5, (a, b))
T('originaux intacts', all((os.stat(P + v).st_mtime_ns, os.path.getsize(P + v)) == avant[v] for v in V))
T('copies fermées aux autres comptes', os.stat(D + '/films-tv').st_mode & 0o77 == 0 and all(os.stat(f'{D}/films-tv/{x}').st_mode & 0o77 == 0 for x in ls()))
t = {x: os.stat(f'{D}/films-tv/{x}').st_mtime_ns for x in ls()}
films.main(120)
T('second passage : rien à refaire', t == {x: os.stat(f'{D}/films-tv/{x}').st_mtime_ns for x in ls()})
tele.main(cf)
T('la liste donne la version légère, au proche aussi', tv()['verticale.mov'] == ['films-tv/' + F('verticale.mov'), .5625] == tv(Z)['verticale.mov'] and ls(Z) == ls(), (tv(Z), ls(Z)))
CO['cache'][K['anam.mp4']] = ['zoe']
B.ecrit('corrections.json', CO)
tele.main(cf)
T('cachée à un proche : copie retirée partout', F('anam.mp4') + '.mp4' not in ls() + ls(Z) and len(ls(Z)) == 2)
CO['reviews'] = {K['verticale.mov']: 'private'}
B.ecrit('corrections.json', CO)
tele.main(cf)
T('rendue privée : copie retirée partout', ls() == ls(Z) == [F('vieille.avi') + '.mp4'], (ls(), ls(Z)))
vrai = films.convertit
CO['reviews'] = {}
B.ecrit('corrections.json', CO)
tele.main(cf)
films.main(0)


def pendant(p, o, m, stop):   # la vidéo devient privée pendant sa conversion
    CO['reviews'] = {K['verticale.mov']: 'private'}
    B.ecrit('corrections.json', CO)
    tele.main(cf)
    return vrai(p, o, m, stop)


films.convertit = pendant
films.main(120)
films.convertit = vrai
T('rendue privée pendant la conversion : aucune copie', F('verticale.mov') + '.mp4' not in ls(), ls())
CO.update(reviews={}, settings=dict(tele=1, teleFilms=1))
B.ecrit('corrections.json', CO)
tele.main(cf)
films.main(0)


def coupe(p, o, m, stop):
    CO['settings']['teleFilms'] = 0
    B.ecrit('corrections.json', CO)
    time.sleep(5.1)
    return vrai(p, o, m, stop)


films.convertit = coupe
films.main(120)
films.convertit = vrai
T('coupée pendant la conversion : arrêt, sans reste', F('verticale.mov') + '.mp4' not in ls() and not any('partiel' in x for x in ls()), ls())
tele.main(cf)
T('option coupée : copies effacées, proportions gardées', not ls() and not ls(Z) and tv()['verticale.mov'] == ['', .5625])
films._ff[:] = ['']
CO['settings']['teleFilms'] = 1
B.ecrit('corrections.json', CO)
os.unlink(D + '/ia/films-tv.json')
films.main(60)
T('sans les codecs de Synology : signalé, proportions quand même', B.lit('ia/films-tv-etat.json')['outil'] is False and E()[F('verticale.mov')][2] == .5625)
films._ff.clear()
films.main(60)
T('codecs installés ensuite : pris en compte', F('verticale.mov') + '.mp4' in ls())
print(ok, 'réussis,', len(ko), 'en échec', ko)
if not ko:
    shutil.rmtree(R)
sys.exit(bool(ko))
