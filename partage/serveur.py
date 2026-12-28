"""Serveur des partages par lien de SyPhotos. Tourne sous le compte du paquet, qui n'a aucun droit sur les photos ni sur les dossiers personnels ; il ne connaît aucune clé.
   Il ne sait faire que deux choses : rendre un fichier déjà chiffré, et noter la demande d'un appareil.
   N'écoute que sur le NAS lui-même (127.0.0.1), et seulement si le propriétaire a activé l'option : le moteur pose alors PUB/actif.json. Python 3.8, bibliothèque standard seulement."""
import base64, hashlib, ipaddress, json, os, re, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ICI = os.path.dirname(os.path.abspath(__file__))
PUB = os.environ.get('SYPHOTOS_LIENS') or os.path.realpath('/var/packages/SyPhotos/var') + '/liens'
PORT = int(os.environ.get('SYPHOTOS_PORT') or 28791)
ID = r'([A-Za-z0-9_-]{22})'
PAGE = {'/a/page.js': ('page.js', 'text/javascript; charset=utf-8'), '/a/page.css': ('page.css', 'text/css; charset=utf-8')}
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src blob:; media-src blob:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
ENTETES = (('Content-Security-Policy', CSP), ('Referrer-Policy', 'no-referrer'), ('X-Content-Type-Options', 'nosniff'), ('X-Frame-Options', 'DENY'), ('Cross-Origin-Opener-Policy', 'same-origin'), ('Cross-Origin-Resource-Policy', 'same-origin'),
           ('Permissions-Policy', 'camera=(), microphone=(), geolocation=()'), ('X-Robots-Tag', 'noindex, nofollow, noarchive'), ('Cache-Control', 'no-store'))


class Debit:
    """Tant de demandes par période et par clé, sans jamais garder plus de 5 000 clés."""

    def __init__(s, n, t):
        s.n, s.t, s.d, s.v = n, t, {}, threading.Lock()

    def ok(s, k):
        t = time.time()
        with s.v:
            if len(s.d) > 5000:
                s.d = {a: b for a, b in s.d.items() if t - b[0] < s.t}
            if len(s.d) > 5000:
                return False
            a, c = s.d.get(k, (t, 0))
            if t - a >= s.t:
                a, c = t, 0
            s.d[k] = (a, c + 1)
            return c < s.n


LIRE, DEMANDER, GLOBAL = Debit(1500, 60), Debit(6, 3600), Debit(120, 3600)
PLACES = threading.BoundedSemaphore(48)


def visiteur(xff):
    """L'adresse publique la plus à droite : celle qu'a notée le premier relais de la maison. Ce que le visiteur écrit lui-même devant ne compte pas. Une adresse IPv6 compte pour tout son réseau."""
    seul = ''
    for a in reversed(xff.split(',')[-6:]):
        try:
            x = ipaddress.ip_address(a.strip())
        except ValueError:
            break   # rien de ce qui est plus à gauche n'est sûr
        x = getattr(x, 'ipv4_mapped', None) or x
        if x.is_global:
            return str(ipaddress.ip_network(f'{x}/64', False)) if x.version == 6 else str(x)
        seul = seul or str(x)
    return seul or 'local'


def info(i):
    """i.json du lien s'il existe et n'est pas fini. L'heure est vérifiée ici : un lien s'arrête à l'heure dite même si le ménage tarde."""
    try:
        with open(f'{PUB}/{i}/i.json', 'rb') as f:
            b = f.read(4000)
        return b if json.loads(b)['f'] / 1000 > time.time() else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


class H(BaseHTTPRequestHandler):
    server_version, sys_version, protocol_version, timeout = 'SyPhotos', '', 'HTTP/1.1', 30

    def log_message(s, *a):   # aucune trace de qui ouvre quoi
        pass

    def qui(s):
        return visiteur(s.headers.get('X-Forwarded-For') or '')

    def tete(s, c, t, n, plus=()):
        s.send_response(c)
        for k, v in (('Content-Type', t), ('Content-Length', str(n)), *ENTETES, *plus):
            s.send_header(k, v)
        if s.close_connection:
            s.send_header('Connection', 'close')
        s.end_headers()

    def rend(s, b, t='application/json', c=200, plus=()):
        s.tete(c, t, len(b), plus)
        if s.command != 'HEAD':
            s.wfile.write(b)

    def non(s, c=404):
        s.close_connection = True
        s.rend(b'{}', c=c)

    def do_GET(s):
        if not PLACES.acquire(blocking=False):
            return s.non(503)
        try:
            s.lire()
        except OSError:   # connexion coupée
            s.close_connection = True
        finally:
            PLACES.release()

    do_HEAD = do_GET

    def lire(s):
        if not LIRE.ok(s.qui()):
            return s.non(429)
        p = s.path
        if p == '/a/ok':   # bouton « Tester » de l'app, ouverte à une autre adresse
            return s.rend(b'{"syphotos":1}', plus=(('Access-Control-Allow-Origin', '*'),))
        if p in PAGE:
            with open(f'{ICI}/{PAGE[p][0]}', 'rb') as f:
                return s.rend(f.read(), PAGE[p][1])
        if re.fullmatch('/' + ID, p):   # même page pour tout lien, vrai ou inventé
            with open(ICI + '/page.html', 'rb') as f:
                return s.rend(f.read(), 'text/html; charset=utf-8')
        m = re.fullmatch(f'/l/{ID}/(?:(i|m)|([vg][1-9][0-9]{{0,5}})|r/{ID})', p)
        j = m and info(m[1])
        if not j:
            return s.non()
        if m[2] == 'i':
            return s.rend(j)
        try:
            f = open(f'{PUB}/{m[1]}/' + (m[2] or m[3] or f'r/{m[4]}.json'), 'rb')
        except OSError:
            return s.non()
        with f:   # noms composés de lettres et de chiffres seulement : aucun chemin possible
            n = os.fstat(f.fileno()).st_size
            s.tete(200, 'application/octet-stream', n)
            while s.command != 'HEAD' and n > 0:
                b = f.read(min(n, 1 << 18))
                if not b:
                    s.close_connection = True
                    break
                s.wfile.write(b)
                n -= len(b)

    def do_POST(s):
        s.close_connection = True
        if not PLACES.acquire(blocking=False):
            return s.non(503)
        try:
            if not LIRE.ok(s.qui()):
                return s.non(429)
            m, n = re.fullmatch(f'/l/{ID}/d', s.path), s.headers.get('Content-Length', '')
            j = m and info(m[1])
            if not j or json.loads(j).get('m') != 'ap' or not re.fullmatch(r'[0-9]{1,4}', n) or not 0 < int(n) <= 1000:
                return s.non()
            x = json.loads(s.rfile.read(int(n)))
            pk = x['pk']
            if not re.fullmatch(r'[A-Za-z0-9_-]{87}', pk):
                return s.non(400)
            k = base64.urlsafe_b64decode(pk + '==')
            if len(k) != 65 or k[0] != 4:
                return s.non(400)
            r, d = base64.urlsafe_b64encode(hashlib.sha256(k).digest()).decode()[:22], f'{PUB}/{m[1]}/d'
            if os.path.exists(f'{PUB}/{m[1]}/r/{r}.json') or os.path.exists(f'{d}/{r}.json'):
                return s.rend(b'{"ok":1}')
            if len(os.listdir(d)) >= 12 or not DEMANDER.ok(s.qui()) or not GLOBAL.ok(''):
                return s.non(429)
            with open(f'{d}/{r}.tmp', 'w', encoding='utf8') as f:
                json.dump(dict(pk=pk, nom=str(x.get('nom', ''))[:30], app=str(x.get('app', ''))[:20]), f)
            os.chmod(f'{d}/{r}.tmp', 0o644)
            os.replace(f'{d}/{r}.tmp', f'{d}/{r}.json')
            s.rend(b'{"ok":1}')
        except (ValueError, KeyError, TypeError, AttributeError):
            s.non(400)
        except OSError:
            s.non()
        finally:
            PLACES.release()


class Srv(ThreadingHTTPServer):
    daemon_threads, request_queue_size, n = True, 32, threading.BoundedSemaphore(200)   # au-delà, la connexion est fermée : la mémoire du NAS reste bornée

    def handle_error(s, *a):   # ni trace ni adresse dans un journal
        pass

    def process_request(s, r, a):
        if s.n.acquire(blocking=False):
            super().process_request(r, a)
        else:
            s.shutdown_request(r)

    def process_request_thread(s, r, a):
        try:
            super().process_request_thread(r, a)
        finally:
            s.n.release()


def lisible(p):
    try:
        os.listdir(p) if os.path.isdir(p) else open(p, 'rb').close()
        return True
    except OSError:
        return False


def actif():
    """Dossiers qu'il ne doit pas pouvoir lire, donnés par le moteur. None tant que l'option est coupée."""
    try:
        with open(PUB + '/actif.json', encoding='utf8') as f:
            p = json.load(f)['p']
        return p if isinstance(p, list) and p and all(isinstance(x, str) for x in p) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def isole(p):
    """Refuse d'écouter s'il peut lire les photos ou les réponses : l'isolement est contrôlé, jamais supposé."""
    return os.getuid() != 0 and not any(lisible(x) for x in p)


def refus(t):
    """Une seule écriture par changement : l'app affiche la raison."""
    f = PUB + '/refus.txt'
    if t:
        with open(f, 'w', encoding='utf8') as g:
            g.write(t)
    elif os.path.exists(f):
        os.unlink(f)


def main(tour=5):
    os.umask(0o022)
    os.makedirs(PUB, exist_ok=True)
    os.chmod(PUB, 0o1777)   # le moteur, sous le compte du propriétaire, y pose ses dossiers
    srv, dit, vu = None, None, 0
    while True:
        p = actif()
        if p is None:
            r = ''
        elif srv and time.time() - vu < 600:
            r = dit
        else:
            r, vu = '' if isole(p) else 'droits', time.time()
        if srv and (p is None or r):
            srv.shutdown()
            srv.server_close()
            srv = None
        if p is not None and not r and not srv:
            try:
                srv = Srv(('127.0.0.1', PORT), H)
                threading.Thread(target=srv.serve_forever, daemon=True).start()
            except OSError:
                srv, r = None, 'port'
        if r != dit:
            refus(r)
            dit = r
        time.sleep(tour)


if __name__ == '__main__':
    main(float(os.environ.get('SYPHOTOS_TOUR') or 5))
