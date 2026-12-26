<p align="center"><img src="icones/icon_256.png" width="96" alt=""></p>
<h1 align="center">SyPhotos</h1>
<p align="center">Une photothèque plus complète pour ton NAS Synology. Gratuite, libre, et tout reste chez toi.<br><a href="README.en.md">English version</a></p>

![Photothèque](docs/phototheque.jpg)

*Toutes les images de cette page sont fabriquées : aucune vraie photo.*

SyPhotos a été **créée avec l'aide de [Claude](https://claude.com), dans le but de dépasser les limitations de l'app native** Synology Photos. Tu continues d'envoyer tes photos avec l'outil de Synology ; SyPhotos lit les mêmes dossiers et propose une interface plus complète et des fonctions avancées.

> [!WARNING]
> **Première version, à considérer comme une bêta.** Le moteur et l'app sont essayés sur des images fabriquées, mais ce paquet n'a pas encore été installé sur un vrai NAS. Garde une sauvegarde de tes photos ailleurs que sur le NAS, et commence sans activer les options qui touchent aux fichiers.

## Ce que l'app sait faire

- **Personnes** : regroupe les visages, propose des rapprochements, fiche par personne, anniversaires, liens de famille.
- **Objets, animaux, lieux, tags** : cherche « plage » ou « vélo », réunit les photos d'un même animal, carte des lieux sans service extérieur.
- **Tri** : doublons, photos ratées, vieux scans à dater, photos intimes mises de côté pour que tu décides.
- **Albums et souvenirs** : tes albums, les photos du jour des autres années, diaporama, filtres croisés.
- **Famille** : chaque compte du NAS voit seulement ce que tu choisis. Personne n'a accès sans ton accord.
- **État du NAS** : disques, place libre, téléphone qui n'envoie plus rien.

![Personnes](docs/personnes.jpg)

## Tout est en option

Au départ, **aucune photo n'est déplacée, renommée ni supprimée**. Chaque action s'active séparément :

| Option | Ce qu'elle fait |
|---|---|
| Copier les photos des téléphones | De `homes/<compte>/Photos/MobileBackup` vers `photo/2024/2024-08` |
| Vider le dossier du téléphone | Seulement après relecture de la copie, octet par octet |
| Nom des fichiers | Ne pas y toucher (choix de départ), une convention prête à l'emploi, ou la tienne |
| Sortir les photos privées | Du dossier commun vers ton espace personnel |
| Écrire tags et dates | Dans les JPEG, sans recompresser. L'original est gardé |
| Vider la corbeille | Après 30 jours |

### Nom des fichiers

| Convention | Exemple |
|---|---|
| Ne pas y toucher | `IMG_1234.jpg` |
| Date et heure | `2024-08-15_14-30-05.jpg` |
| Date compacte | `20240815_143005.jpg` |
| Date et nom d'origine | `2024-08-15_IMG_1234.jpg` |
| Date et lieu | `2024-08-15 14h30 Nice.jpg` |
| Date et événement | `2024-08-15 Vacances IMG_1234.jpg` |
| Personnalisée | à composer : année, mois, jour, heure, minute, seconde, lieu, pays, événement, compte, nom d'origine |

Seules les photos copiées des téléphones sont renommées, sauf si tu demandes toute la photothèque. Le nom d'origine est gardé et peut être remis.

![Nom des fichiers](docs/nommage.jpg)

## Quel NAS faut-il ?

- **DSM 7.2 ou plus récent.**
- **Pour l'analyse** (visages, objets, animaux, photos intimes) : un processeur **64 bits**, Intel, AMD ou ARM (`x86_64` ou `aarch64`). 4 Go de mémoire conseillés, et environ 1 Go libre pour les modèles.
- Les modèles à processeur ARM 32 bits (`armv7`) peuvent afficher la photothèque, sans analyse.
- Btrfs est conseillé : il permet de montrer à un proche une partie seulement des photos.

Le premier passage est long : de quelques heures à plusieurs jours selon le NAS et le nombre de photos. Il reprend où il en était.

## Installation

Ni SSH, ni ligne de commande, ni droits root.

1. Dans DSM, active le service d'accueil des utilisateurs : Panneau de configuration, Utilisateur et groupe, Avancé.
2. Télécharge le fichier `.spk` depuis la page [Releases](../../releases).
3. Centre de paquets, **Installation manuelle**, choisis le fichier. DSM prévient que l'éditeur n'est pas vérifié : c'est le cas de tout paquet hors du catalogue de Synology.
4. Ouvre SyPhotos avec un compte administrateur. L'assistant demande tes dossiers et tes options.
5. L'assistant donne une commande à coller dans le **Planificateur de tâches**, à lancer toutes les 15 minutes avec ton compte.

Adresse directe : `https://<ton-nas>/SyPhotos/`

**Désinstaller** : Centre de paquets, SyPhotos, Désinstaller, puis supprime la tâche planifiée. Tes photos ne bougent pas. Le dossier `SyPhotos` de ton espace personnel reste : il contient ta corbeille, tes photos privées et les originaux gardés. Regarde dedans avant de l'effacer.

## Vie privée

- Toute l'analyse se fait sur le NAS. Aucune photo, aucun nom, aucune statistique n'est envoyée.
- Internet sert seulement à télécharger les bibliothèques, les modèles et la liste des villes, depuis PyPI, GitHub, Hugging Face et GeoNames.
- Les données (`homes/<toi>/SyPhotos`) ne sont lisibles que par toi et les administrateurs du NAS.
- Regrouper des visages crée des données biométriques. Pour un usage hors du cadre familial, renseigne-toi sur la loi.

## Limites connues

- Interface en français seulement pour l'instant.
- Le contrôle des photos intimes se trompe parfois, dans les deux sens. Regarde l'aperçu « Voir comme » avant d'ouvrir un accès.
- Les seuils du modèle OpenCV pour les visages sont prudents et n'ont pas été mesurés sur de vraies photothèques.
- Sans Btrfs, un proche peut voir toute la photothèque ou rien.
- Un fichier déplacé ou renommé par SyPhotos peut sortir des albums de Synology Photos.
- Certaines vidéos anciennes (AVI, WMV) ne se lisent pas dans le navigateur.

## Contribuer

Tout le monde est bienvenu, même sans savoir programmer : un essai sur ton modèle de NAS, une traduction ou un problème bien décrit aident beaucoup. Voir [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

Code sous licence [MIT](LICENSE). Modèles et données : [LICENCES-TIERCES.md](LICENCES-TIERCES.md). Noms des villes : [GeoNames](https://www.geonames.org/), CC BY 4.0.

Projet indépendant, **non affilié à Synology ni à Anthropic**. Synology, DSM et Synology Photos sont des marques de Synology Inc.
