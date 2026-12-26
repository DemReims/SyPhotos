"""Installation des modèles, avec un serveur local qui coupe la connexion. Rien n'est téléchargé d'internet."""
import hashlib, http.server, io, os, shutil, sys, tempfile, threading, zipfile
R = tempfile.mkdtemp(prefix='syphotos-')
os.environ.update(SYPHOTOS_RACINE=R, SYPHOTOS_COMPTE='proprio')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../moteur')
os.makedirs(R + '/homes/proprio')
import base as B, modeles as M
gros, z = os.urandom(3 << 20), io.BytesIO()
with zipfile.ZipFile(z, 'w') as a:
    a.writestr('x/m.onnx', b'modele')
v = io.BytesIO()
with zipfile.ZipFile(v, 'w') as a:
    a.writestr('cities500.txt', '\t'.join(['1', 'Paris', 'Paris', '', '48.85', '2.35', 'P', 'PPLC', 'FR', '', '11', '', '', '', '2138551', '', '35', 'Europe/Paris', '']) + '\n')
F = {'/gros.onnx': gros, '/m.zip': z.getvalue(), '/cities500.zip': v.getvalue(), '/admin1CodesASCII.txt': 'FR.11\tÎle-de-France\tx\t1\n'.encode()}
vus = []


class S(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        b, g = F[s.path], s.headers.get('Range')
        o = int(g[6:-1]) if g else 0
        vus.append((s.path, o))
        s.send_response(206 if g else 200)
        s.send_header('Content-Length', str(len(b) - o))
        s.end_headers()
        s.wfile.write(b[o:] if o or s.path != '/gros.onnx' else b[:2 << 20])   # la première fois, coupure aux deux tiers

    def log_message(s, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), S)
threading.Thread(target=srv.serve_forever, daemon=True).start()
U = 'http://127.0.0.1:%d/' % srv.server_port
h = lambda b: hashlib.sha256(b).hexdigest()
M.MODELES.update(yunet=[('gros.onnx', U + 'gros.onnx', len(gros), h(gros), None)], insightface=[('m.onnx', U + 'm.zip', len(z.getvalue()), h(b'modele'), 'x/m.onnx')])
B.outil = lambda: True
M.villes.__defaults__ = (U,)
non = dict(iaIntime='non', iaAnimaux=0, iaObjets=0)
cf = lambda **k: {**B.CONFIG, 'analyse': 1, **k}
r = {**B.REGLAGES, **non}
assert M.voulus(cf(modeles=dict(visages='insightface')), r) == ['yunet'], 'licence non acceptée'
assert M.voulus(cf(), B.REGLAGES) == ['yunet', 'image', 'animaux', 'objets']
for _ in range(2):
    try:
        M.installe(cf(), r)
    except Exception as e:
        print('coupure :', type(e).__name__)
assert M.pret('yunet') and open(M.chemin('gros.onnx'), 'rb').read() == gros and ('/gros.onnx', 2 << 20) in vus, vus
assert 'Île-de-France' in open(R + '/homes/proprio/SyPhotos/ia/villes.tsv', encoding='utf8').read()
c = cf(modeles=dict(visages='insightface'), licences=dict(insightface='2026'))
F['/m.zip'] = F['/m.zip'].replace(b'modele', b'mauvai')
try:
    M.installe(c, r)
    raise SystemExit('un fichier abîmé a été accepté')
except (OSError, zipfile.BadZipFile):
    pass
F['/m.zip'] = z.getvalue()
shutil.rmtree(R + '/homes/proprio/SyPhotos/ia/telechargement', ignore_errors=True)
M.installe(c, r)
assert M.pret('insightface')
shutil.rmtree(R)
print('installation des modèles : réussi')
