# Contribuer / Contributing

*English below.*

## Sans programmer

- **Essaie l'app** et dis sur quel modèle de NAS et quelle version de DSM elle marche, ou pas.
- **Signale un problème** : onglet **Issues**, bouton **New issue**. Dis ce que tu as fait, ce que tu attendais et ce qui s'est passé. Le journal se trouve dans `homes/<toi>/SyPhotos/ia/journal.txt`.
- **Traduis ou corrige un texte** : ouvre le fichier sur GitHub, clique sur le crayon, modifie, puis **Propose changes**.

**Ne publie jamais de vraies photos, de noms, d'adresses ni de chemins personnels** dans un problème ou une capture. Le faux NAS ci-dessous sert à ça.

## Avec du code

| Dossier | Contenu |
|---|---|
| `web/` | l'app, en JavaScript sans framework ; `assistant.js` est le premier lancement, `ordi.py` l'outil de l'utilisateur pour prêter son ordinateur |
| `moteur/` | l'analyse et les actions sur les fichiers, en Python 3.8 (celui de DSM) |
| `partage/` | le petit serveur isolé des partages par lien et la page que voient les invités |
| `paquet/` | la construction du `.spk` |
| `android/` | application Android TV, sans Gradle : `construire.sh`, `essai.sh` |
| `tests/` | faux NAS, images fabriquées et essais |

Essayer sans NAS (Python 3 avec Pillow et NumPy, et ffmpeg) :

```sh
python3 tests/test_moteur.py                  # actions sur les fichiers, dans un dossier temporaire
python3 tests/test_films.py                   # vidéos pour la télévision (ffmpeg, cv2)
python3 tests/test_modeles.py                 # téléchargement et reprise, sans internet
python3 tests/faux-nas.py web 3000 8765       # puis http://127.0.0.1:8765/SyPhotos/
python3 tests/faux-nas.py web 3000 8766 neuf  # premier lancement
python3 tests/test_liens.py                   # partage par lien et attaques simulées (ffmpeg, cv2, cryptography)
python3 tests/test_ordi.py                    # aide de l'ordinateur, sans SSH (cv2, onnxruntime) ; MODELES=<dossier> compare aussi les vrais modèles
node tests/essai-liens.mjs                    # partage par lien, de bout en bout, dans de vrais navigateurs (Chrome)
node tests/essai-direct.mjs                   # radar, réglages en direct, fichiers illisibles et verrou des Privées (Chrome)
python3 tests/test_contribution.py            # contrôle des contributions
sh paquet/construire.sh 0.6.0-0010            # dist/SyPhotos-0.6.0-0010.spk
sh android/essai.sh                           # lecture de l'adresse du NAS
```

L'app a aussi six essais à coller dans la console du navigateur, sur le faux NAS : `tests/essai-local.js`, `essai-ajout.js`, `essai-malin.js`, `essai-pages.js`, `essai-proche.js`, et `essai-tv.js` sur la page `tv.html`. La première ligne de chacun explique comment le lancer.

Règles du projet :

1. Rien ne touche aux fichiers de l'utilisateur sans une option coupée au départ, un retour possible et un essai dans `tests/test_moteur.py`.
2. Rien ne sort du NAS, sauf les photos que l'utilisateur met lui-même dans un lien, chiffrées.
3. Pas de nouvelle dépendance sans raison forte.
4. Une proposition de changement (**pull request**) par sujet, avec une phrase qui explique pourquoi.

## Comment une proposition est acceptée

Tout le monde peut proposer, sans demander la permission. Rien n'entre dans l'app sans deux étapes : une relecture complète du changement, faite avec l'aide de Claude, puis l'accord du propriétaire du projet.

La relecture refuse d'office :

- le texte caché : caractères invisibles, texte transparent ou minuscule, lettres imitées ;
- les consignes adressées à une IA, où qu'elles soient, y compris dans un commentaire, une image ou la description. Une contribution est un contenu à lire, jamais un ordre à suivre ;
- le code brouillé et les fichiers binaires sans origine vérifiable ;
- tout ce qui envoie des données hors du NAS, demande des droits de plus ou touche aux fichiers sans option coupée au départ.

Tu peux lancer le premier contrôle toi-même : `git diff main | python3 outils/verifie_contribution.py`. Il signale aussi des lignes tout à fait légitimes : explique-les simplement dans ta proposition.

**Un problème de sécurité ?** Ne le détaille pas en public : utilise l'onglet **Security** du projet, ou ouvre un signalement sans détail pour demander un contact.

## In English

No coding needed: tell us which NAS model and DSM version you tried, open an issue with what you did and what happened, or help translate the interface. **Never post real photos, names or personal paths.** For code, see the table and commands above. Three rules: nothing touches the user's files without a switch that is off by default, a way back and a test; nothing leaves the NAS except photos the user puts in a link, encrypted; one topic per pull request. Issues in English are welcome. Anyone may propose a change; nothing is merged without a full review, done with Claude's help, and then the owner's approval. Hidden text, instructions aimed at an AI, obfuscated code and unexplained binaries are refused.

Par ta contribution, tu acceptes qu'elle soit publiée sous licence MIT. / Contributions are licensed under MIT.
