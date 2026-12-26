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
| `web/` | l'app, en JavaScript sans framework ; `assistant.js` est le premier lancement |
| `moteur/` | l'analyse et les actions sur les fichiers, en Python 3.8 (celui de DSM) |
| `paquet/` | la construction du `.spk` |
| `tests/` | faux NAS, images fabriquées et essais |

Essayer sans NAS (Python 3 avec Pillow et NumPy, et ffmpeg) :

```sh
python3 tests/test_moteur.py                  # actions sur les fichiers, dans un dossier temporaire
python3 tests/test_modeles.py                 # téléchargement et reprise, sans internet
python3 tests/faux-nas.py web 3000 8765       # puis http://127.0.0.1:8765/SyPhotos/
python3 tests/faux-nas.py web 3000 8766 neuf  # premier lancement
sh paquet/construire.sh 0.1.0-0001            # dist/SyPhotos-0.1.0-0001.spk
```

Règles du projet :

1. Rien ne touche aux fichiers de l'utilisateur sans une option coupée au départ, un retour possible et un essai dans `tests/test_moteur.py`.
2. Rien ne sort du NAS.
3. Pas de nouvelle dépendance sans raison forte.
4. Une proposition de changement (**pull request**) par sujet, avec une phrase qui explique pourquoi.

## In English

No coding needed: tell us which NAS model and DSM version you tried, open an issue with what you did and what happened, or help translate the interface. **Never post real photos, names or personal paths.** For code, see the table and commands above. Three rules: nothing touches the user's files without a switch that is off by default, a way back and a test; nothing leaves the NAS; one topic per pull request. Issues in English are welcome.

Par ta contribution, tu acceptes qu'elle soit publiée sous licence MIT. / Contributions are licensed under MIT.
