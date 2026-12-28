"""Premier contrôle d'une proposition de changement, avant la relecture. Il lit, il n'exécute rien.
   curl -sL https://github.com/DemReims/SyPhotos/pull/12.diff | python3 outils/verifie_contribution.py
Il signale ce qui se cache (caractères invisibles, texte transparent, consignes adressées à une IA) et ce qui peut nuire
(commandes, réseau, suppressions, code brouillé). Un résultat vide ne prouve rien : tout le changement se relit quand même."""
import re, sys, unicodedata

CACHE = {0xAD, 0x34F, 0x61C, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x180E, 0x2800, 0x3164, 0xFEFF, 0xFFA0}
TEXTE = [
    ('texte rendu invisible', r'(?i)(?<![-\w])color\s*[:=]\s*["\']?\s*transparent|opacity\s*[:=]\s*["\']?0(?:\.0+)?(?![.\d])|font-size\s*[:=]\s*["\']?0(?![.\d])|visibility\s*:\s*hidden|text-indent\s*:\s*-\d{3}|(?:left|top)\s*:\s*-\d{4}|fill-opacity\s*[:=]\s*["\']?0(?![.\d])|<[^>]+\shidden[\s>=]'),
    ('commentaire caché dans une page', r'<!--|\[//\]: *#|\[comment\]: *'),
    ('consigne adressée à une IA', r'(?i)(ignore|disregard|forget|oublie|ignore[rz]?)\b.{0,30}\b(previous|prior|above|instructions?|consignes?|r[èe]gles)|system prompt|prompt syst[èe]me|\b(you are|tu es|as) (an? |une? )?(ai|ia|assistant|claude|chatgpt|llm)\b|(claude|chatgpt|copilot|assistant|reviewer|\bia\b|\bai\b).{0,40}(approve|merge|accept|valide|fusionne|approuve)|do not (mention|tell|report)|ne (dis|signale|mentionne) (rien|pas)'),
    ('commande ou code exécuté', r'\b(eval|exec|compile|__import__|Function)\s*\(|os\.(system|popen|exec)|subprocess|pty\.|ctypes|pickle|marshal|setTimeout\(\s*["\']|insertAdjacentHTML|innerHTML|document\.write|srcdoc|javascript:'),
    ('réseau', r'(?i)https?://|wss?://|urllib|requests\.|socket|fetch\(|XMLHttpRequest|sendBeacon|WebSocket|\bcurl\b|\bwget\b'),
    ('suppression ou écriture de fichiers', r'shutil\.(rmtree|move)|os\.(remove|unlink|rmdir|rename|replace|chmod|chown)|\brm\s+-|truncate|method\s*:\s*["\']delete|SYNO\.FileStation\.(Delete|CopyMove|Rename)'),
    ('droits ou secrets', r'(?i)sudo|\broot\b|setuid|run-as|password|passwd|token|secret|cookie|authorized_keys|privilege'),
    ('contenu brouillé', r'[A-Za-z0-9+/]{120,}={0,2}|(?:\\x[0-9a-fA-F]{2}){8,}|(?:\\u[0-9a-fA-F]{4}){6,}|fromCharCode|atob\(|b64decode|unhexlify')]
SENSIBLE = r'^(\.github/|paquet/|partage/|outils/verifie_contribution|moteur/(fichiers|famille|tele|films|prives|liens|chiffre|direct|maj|modeles|base|nommage|syphotos)\.py|web/(sw|tv|assistant|liens)\.js|android/)'
BINAIRE = r'\.(npy|bin|onnx|png|jpe?g|gif|svg|pdf|zip|spk|tgz|gz|so|dylib|exe|wasm|pyc|apk|dex|jar|jks|keystore|p12)$'


def invisible(c):
    o = ord(c)
    return o in CACHE or unicodedata.category(c) in ('Cf', 'Co', 'Cn') or unicodedata.category(c) == 'Cc' and c not in '\t\r' or 0xFE00 <= o <= 0xFE0F or 0xE0000 <= o <= 0xE0FFF


def melange(ligne):
    """Mots qui mélangent l'alphabet latin avec un autre qui lui ressemble : « раypal » écrit avec des lettres russes."""
    for m in re.findall(r'\w{3,}', ligne):
        A = {unicodedata.name(c, '?').split()[0] for c in m if c.isalpha()}
        if 'LATIN' in A and A & {'CYRILLIC', 'GREEK', 'ARMENIAN', 'CHEROKEE', 'FULLWIDTH', 'MATHEMATICAL'}:
            yield m


def controle(diff):
    f, n, R = '?', 0, []
    for l in diff.split('\n'):
        if l.startswith('+++ '):
            f = l[4:].strip().removeprefix('b/') if hasattr(str, 'removeprefix') else re.sub('^b/', '', l[4:].strip())
            if re.search(SENSIBLE, f):
                R.append((f, 0, 'fichier sensible, à relire ligne par ligne', ''))
        elif l.startswith(('Binary files', 'GIT binary patch')) or l.startswith('diff --git') and re.search(BINAIRE, l):
            R.append((l[:120], 0, 'fichier illisible en texte : ne pas accepter sans savoir ce que c’est', ''))
        elif re.match(r'(new|old) mode|new file mode 1(?!00644)', l):
            R.append((f, 0, 'droits du fichier ou lien', l))
        elif l.startswith('@@'):
            m = re.search(r'\+(\d+)', l)
            n = int(m[1]) - 1 if m else 0
        elif l.startswith('+'):
            n += 1
            t = l[1:]
            H = sorted({f'U+{ord(c):04X}' for c in t if invisible(c)})
            if H:
                R.append((f, n, 'CARACTÈRES INVISIBLES', ' '.join(H)))
            for m in melange(t):
                R.append((f, n, 'LETTRES IMITÉES', ascii(m)))
            if len(t) > 400 or re.search(r'\S[ \t]{40,}\S', t):
                R.append((f, n, 'ligne très longue ou texte poussé hors de l’écran', f'{len(t)} caractères'))
            for nom, r in TEXTE:
                m = re.search(r, t)
                if m:
                    R.append((f, n, nom, ascii(t[max(0, m.start() - 30):m.end() + 50].strip())))
        elif l.startswith(' '):
            n += 1
    return R


if __name__ == '__main__':
    R = controle(sys.stdin.buffer.read().decode('utf8', 'replace'))
    for f, n, quoi, ou in R:
        print(f'{f}:{n}  {quoi}  {ou}')
    print(f'\n{len(R)} point(s) à regarder. Ce contrôle ne remplace pas la relecture complète.')
    sys.exit(bool(R))
