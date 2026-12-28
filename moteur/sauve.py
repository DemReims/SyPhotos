"""Copie quotidienne des réponses données dans l'app : sauvegardes/AAAA-MM-JJ.json. 30 jours sont gardés, puis la première copie de chaque mois."""
import os, re, time
import base as B

SUIVI = ('names', 'merges', 'reviews', 'tags', 'dates', 'faces', 'albums')


def perdu(a, b):
    """Vrai si b a perdu plus de 30 % d'une rubrique qui comptait au moins 20 réponses dans a."""
    return any(len(a.get(k) or {}) >= 20 and len(b.get(k) or {}) < .7 * len(a[k]) for k in SUIVI)


def main(jour=None):
    S, src = B.data() + '/sauvegardes', B.data() + '/corrections.json'
    jour = jour or time.strftime('%Y-%m-%d')
    if not os.path.exists(src) or os.path.exists(f'{S}/{jour}.json') and os.path.getmtime(f'{S}/{jour}.json') >= os.path.getmtime(src):
        return
    d = {k: v for k, v in B.corrections().items() if k != 'liens'}   # la clé d'un lien arrêté ne doit rester nulle part
    os.makedirs(S, 0o700, exist_ok=True)
    J = sorted(x for x in os.listdir(S) if re.fullmatch(r'\d{4}-\d\d-\d\d\.json', x))
    try:
        av = B.lit(J[-1], {}, S) if J else {}
    except ValueError:
        av = {}
    n = jour + ('-suspect' if perdu(av, d) else '') + '.json'
    B.ecrit(n, d, S)
    L = {x['f']: x for x in B.lit('liste.json', [], S)}
    L[n] = dict(f=n, j=jour, t=B.maintenant(), **{k: len(d.get(k) or {}) for k in SUIVI})
    for x in sorted(os.listdir(S)):   # ménage : seulement les copies faites ici
        m = re.fullmatch(r'(\d{4}-\d\d)-\d\d(-suspect)?\.json', x)
        if m and (time.mktime(time.strptime(jour, '%Y-%m-%d')) - time.mktime(time.strptime(x[:10], '%Y-%m-%d'))) / 86400 > 30:
            if m[2] or x != min(y for y in os.listdir(S) if re.fullmatch(m[1] + r'-\d\d\.json', y)):
                os.unlink(f'{S}/{x}')
    B.ecrit('liste.json', sorted((x for n, x in L.items() if os.path.exists(f'{S}/{n}')), key=lambda x: x['f'], reverse=True), S)
