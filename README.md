<p align="center"><img src="icones/icon_256.png" width="96" alt=""></p>
<h1 align="center">SyPhotos</h1>
<p align="center">Une photothèque plus complète pour ton NAS Synology. Gratuite, libre, et tout reste chez toi.<br><a href="README.en.md">English version</a></p>

![Photothèque](docs/phototheque.jpg)

*Démonstration : cette famille n'existe pas. Les personnes sont créées par une IA, les paysages et animaux sont des photos libres de [StockSnap](https://stocksnap.io), et les noms, dates et lieux sont inventés. [Crédits](LICENCES-TIERCES.md#images-de-la-présentation--pictures-on-the-project-page)*

**En bref**

- **Retrouve** une photo par personne, animal, objet, lieu, tag ou date.
- **Protège** les photos intimes avant tout partage avec la famille.
- **Range** : doublons, photos ratées, vieux scans sans date, nom des fichiers.
- **Garde tout chez toi** : l'analyse se fait sur ton NAS, sans abonnement ni compte.

> [!TIP]
> **Le projet est ouvert à tous.** Une idée, un problème, une traduction, un essai sur ton NAS ou du code : [propose-le ici](../../issues/new/choose), même si tu ne sais pas programmer. [Comment contribuer](CONTRIBUTING.md)

SyPhotos a été **créée avec l'aide de [Claude](https://claude.com), dans le but de dépasser les limitations de l'app native** Synology Photos. Tu continues d'envoyer tes photos avec l'outil de Synology ; SyPhotos lit les mêmes dossiers et propose une interface plus complète et des fonctions avancées.

> [!WARNING]
> **Version jeune, à considérer comme une bêta.** Le moteur et l'app sont essayés sur des images fabriquées. Une première installation réussie sur un vrai NAS nous a été signalée (DSM 7.4), mais toutes les fonctions n'y ont pas été essayées. Les changements de chaque version sont dans [NOUVEAUTES.md](NOUVEAUTES.md). Garde une sauvegarde de tes photos ailleurs que sur le NAS, et commence sans activer les options qui touchent aux fichiers.

## Toutes les fonctions

[Retrouver](#retrouver-ses-photos) · [Photos intimes et privées](#photos-intimes-et-privées) · [Famille](#partager-avec-la-famille) · [Lien](#partager-par-lien-sans-compte) · [Tri](#faire-le-tri) · [Albums et souvenirs](#albums-et-souvenirs) · [Affichage](#regarder-et-personnaliser) · [Téléphones et fichiers](#téléphones-et-fichiers) · [État du NAS](#surveiller-le-nas)

Chaque page peut être masquée, chaque recherche coupée. Tes réponses sont enregistrées sur le NAS et te suivent sur tous tes appareils.

### Retrouver ses photos

**Photothèque.** Toutes tes photos et vidéos par jour, mois ou année, avec une frise à droite pour sauter à une période. La recherche comprend les événements, lieux, objets, tags, mois et années.

**Personnes.** Le NAS repère les visages et réunit ceux qui se ressemblent. Tu donnes un nom une fois, il l'applique aux autres photos. Quand il hésite, il demande « Est-ce Camille ? » : tu réponds oui, non ou passer. La **vérification rapide** montre d'un coup tous les visages proposés pour une personne. Un visage mal placé se corrige, deux groupes se réunissent, une personne peut être masquée. Si tu indiques une date de naissance, personne n'est reconnu sur une photo prise avant.

<p align="center"><img src="docs/questions.jpg" width="820" alt="« Est-ce Zoé ? » et prochains anniversaires"><br><em>« Est-ce Zoé ? » et prochains anniversaires</em></p>

<p align="center"><img src="docs/personnes.jpg" width="820" alt="Personnes : portraits et liens de famille"><br><em>Personnes : portraits et liens de famille</em></p>

**Fiche d'une personne.** Naissance et âge, première et dernière photo, proches les plus présents, prochain anniversaire et liens de famille : indique « enfant » ou « conjoint », l'app en déduit grands-parents, cousins ou belle-famille. **Au fil des ans** fait défiler un portrait par année.

<p align="center"><img src="docs/fiche.jpg" width="820" alt="Fiche d’une personne"><br><em>Fiche d’une personne</em></p>

**Animaux.** Le NAS repère les animaux et réunit les photos d'un même compagnon, à qui tu donnes un nom. Deux animaux de même race peuvent être confondus : tu corriges en quelques clics.

<p align="center"><img src="docs/animaux.jpg" width="820" alt="Animaux"><br><em>Animaux</em></p>

**Objets et scènes.** Près de 300 mots sont reconnus sans rien étiqueter : plage, gâteau, vélo, sapin de Noël, document… Tu peux ajouter les tiens, et retirer une photo qui n'a rien à faire là.

<p align="center"><img src="docs/objets.jpg" width="820" alt="Objets et scènes"><br><em>Objets et scènes</em></p>

**Lieux.** Les positions enregistrées dans les photos deviennent des villes et des pays, à voir en liste ou sur une carte. Le calcul et la carte sont faits sur place : aucune position n'est envoyée. Un lieu peut être renommé, par exemple « Chez Mamie ».

<p align="center"><img src="docs/carte.jpg" width="820" alt="Lieux sur la carte"><br><em>Lieux sur la carte</em></p>

**Tags.** Ceux de Synology Photos sont repris. Tu peux en ajouter à une photo ou à toute une sélection, les renommer, les réunir ou les supprimer. Le nom des personnes reconnues devient un tag automatique.

<p align="center"><img src="docs/informations.jpg" width="820" alt="Photo ouverte, avec date, lieu, tags et visages"><br><em>Photo ouverte, avec date, lieu, tags et visages</em></p>

**Filtres croisés.** Combine personnes, objets, lieu, années et type. Par exemple : Camille et Léo, à la plage, à Nice, entre 2019 et 2021.

<p align="center"><img src="docs/filtres.jpg" width="820" alt="Filtres croisés : ici, toutes les photos de Zoé"><br><em>Filtres croisés : une personne, à la plage</em></p>

**Favoris et vidéos.** Un cœur sur une photo la range dans Favoris, propres à chaque compte. Les vidéos ont leur page, et les Live Photos restent attachées à leur photo.

### Photos intimes et privées

**À quoi ça sert.** Une photothèque familiale contient parfois des photos que personne d'autre ne doit voir. SyPhotos les cherche et te laisse décider avant tout partage.

**À vérifier.** Le NAS contrôle photos et vidéos, sur place. Celles qui semblent intimes quittent la photothèque et attendent ta réponse : **garder privée** ou **pas intime**. Tu peux répondre photo par photo, par moment (les photos prises à la suite ensemble) ou en sélection rapide. Les aperçus peuvent être floutés si quelqu'un regarde ton écran. Trois niveaux de prudence : plus il est élevé, plus il y a de photos à vérifier. Le contrôle peut aussi être coupé.

<p align="center"><img src="docs/a-verifier.jpg" width="820" alt="À vérifier (ici, des paysages d’exemple)"><br><em>À vérifier (ici, des paysages d’exemple)</em></p>

**Privées.** Les photos que tu gardes pour toi, qu'elles aient été signalées ou choisies par toi dans la photothèque. Elles disparaissent de la photothèque, des personnes, des albums, des souvenirs et du diaporama. La page les montre floutées à chaque visite, et tu peux les remettre quand tu veux.

**Verrou des Privées.** En option, dans Réglages, Cet appareil. Le flou ne s'enlève qu'avec l'empreinte ou le visage de l'appareil, ou le mot de passe de ton compte DSM, redemandé après 5 minutes sans rien faire. L'app doit être ouverte en https. C'est une protection pour un écran laissé ouvert : elle ne chiffre pas les fichiers.

<p align="center"><img src="docs/privees.jpg" width="820" alt="Privées, floutées à chaque visite"><br><em>Privées, floutées à chaque visite</em></p>

**Où sont les fichiers.** Au départ, ils ne bougent pas : les photos sont masquées dans SyPhotos, mais restent visibles dans DSM pour qui a accès au dossier. Une option les déplace dans ton espace personnel, hors du dossier commun.

**Et pour la famille.** Les photos privées et celles à vérifier ne sont jamais montrées à un proche, et le filtre est alors au niveau le plus prudent, quel que soit ton réglage. Un proche peut aussi retirer ses propres photos de la photothèque commune.

**L'app apprend de tes réponses.** Quand tu as gardé 60 photos privées, le NAS compare chaque nouvelle photo signalée à celles que tu as déjà jugées, et n'arrête plus les fausses alertes habituelles. Cet apprentissage part de zéro : il est propre à ton NAS et n'en sort pas. Une photo très suspecte reste toujours à vérifier. Pour la famille, il ne compte que si tu l'actives. Il demande la recherche d'objets, et se coupe dans Réglages, Photos intimes.

> Aucune détection n'est parfaite : certaines photos passent, d'autres sont signalées à tort. Regarde toujours l'aperçu avant d'ouvrir un accès.

### Partager avec la famille

**Trois choix par compte du NAS** : rien (au départ), les photos où une personne apparaît (avec celles qu'elle a envoyées), ou toute la photothèque. Chacun se connecte avec son propre compte DSM.

**Rien ne s'ouvre par surprise.** Un accès demande la fin du contrôle des photos intimes, sauf si tu as coupé la détection ou l'analyse, puis ton feu vert. Le NAS relit ensuite ce qui serait montré et garde l'accès fermé à la moindre anomalie. Tu peux tout refermer d'un coup.

**Voir comme.** Affiche l'app telle qu'un proche la verra, sans rien enregistrer.

**Partager des photos ou un album.** Choisis des photos, puis les personnes : elles reçoivent un album. Sans autre accès, elles ne verront que lui. Un proche peut aussi te partager les photos qu'il voit, à toi ou aux autres comptes ouverts.

**Cacher une photo à quelqu'un.** Elle disparaît chez cette personne, même dans un album. Chacun garde toujours les siennes. Les informations d'une photo indiquent qui la voit.

<p align="center"><img src="docs/partage.jpg" width="820" alt="Partage, compte par compte"><br><em>Partage, compte par compte</em></p>

**Partager une photo privée.** En option. Dans **Privées**, montre une photo choisie à quelqu'un qui voit déjà toute la photothèque, et arrête quand tu veux. Un proche peut faire de même avec les siennes. La personne en reçoit une copie dans son dossier `SyPhotos/Partagé avec moi` ; ce qu'elle a déjà enregistré ailleurs lui reste. Sans Btrfs, cette copie prend de la place.

**La page Partages.** Tout ce qui est ouvert, réuni au même endroit : liens, accès des comptes, albums et photos privées partagées, avec de quoi les arrêter.

### Partager par lien, sans compte

Coupé au départ : Réglages, Partage. Pour montrer des photos à quelqu'un qui n'a pas de compte sur ton NAS.

**Deux protections au choix.**

- **Appareil autorisé**, le plus sûr. La personne ouvre le lien et te lit le code affiché sur son écran. Tu l'autorises dans l'app. Le lien ne s'ouvre que sur cet appareil : volé ou transféré, il ne sert à rien.
- **Phrase secrète.** La personne tape six mots tirés au hasard. Donne-les autrement que le lien, par exemple de vive voix.

**Ce qui sort du NAS.** Des copies seulement, sans lieu, date ni nom d'appareil, chiffrées avant de quitter ton compte (AES-256-GCM) et déchiffrées sur l'appareil de l'invité. Les photos privées, à vérifier, cachées à un proche, à la corbeille ou d'un espace personnel n'entrent jamais dans un lien.

**Quand ça s'arrête.** Tu choisis de 1 à 90 jours et tu peux arrêter avant. Les copies sont alors effacées du NAS. Ce que la personne a déjà enregistré reste chez elle.

**Ce qu'il faut préparer.** Une adresse publique en `https`, réservée aux liens. Deux façons, au choix ; l'app guide pour les deux.

*Avec Tailscale, conseillé pour débuter.* Rien à régler sur la box, pas de nom de domaine à acheter, et tes invités n'installent rien.

1. Télécharge le paquet Synology sur [le site de Tailscale](https://pkgs.tailscale.com/stable/#spks), puis installe-le à la main dans le Centre de paquets. Celui du Centre de paquets n'est plus suivi.
2. Ouvre Tailscale sur le NAS et crée un compte.
3. Copie la commande affichée dans Réglages, Partage, et exécute-la une fois dans le Planificateur de tâches, avec l'utilisateur root. Elle active « Funnel », la fonction de Tailscale qui ouvre une adresse publique, pour le service des liens seulement.
4. Reviens dans l'app : elle affiche l'accord à donner sur le site de Tailscale, puis retrouve ton adresse en `.ts.net`.

Les données passent par les relais de Tailscale, qui ne peuvent pas les lire. Le débit est limité : une vidéo peut être lente. Le nom du NAS devient public, choisis-en un neutre.

*Avec ta propre adresse.*

1. Un nom qui mène à ta box : un sous-domaine à toi, ou une adresse Synology (Panneau de configuration, Accès externe, DDNS).
2. Panneau de configuration, Portail de connexion, Avancé, **Proxy inversé**. Source : HTTPS, ton adresse, port 443. Destination : HTTP, `localhost`, port `28791`.
3. Un certificat pour cette adresse (Panneau de configuration, Sécurité, Certificat).
4. Le port 443 de la box dirigé vers le NAS. N'ouvre pas les ports de DSM (5000 et 5001) : les liens n'en ont pas besoin.
5. L'adresse à saisir dans Réglages, Partage, avec un bouton pour l'essayer.

> Ouvrir une adresse vers son NAS n'est jamais anodin. Le service des liens est petit et isolé : il tourne sous le compte du paquet, sans droit sur tes photos ni sur les clés, et refuse de s'ouvrir s'il découvre qu'il peut les lire. Tant que l'option est coupée, il n'écoute pas. Si tu n'es pas à l'aise avec ces réglages, crée plutôt un compte à la personne.

L'analyse doit être activée, car ses bibliothèques refont les copies. Les vidéos demandent le paquet « Advanced Media Extensions », et 300 Mo au plus chacune.

**Ce qu'un proche peut faire.** Regarder, ajouter des photos, garder ses favoris et ses réglages, nommer un visage encore sans nom. Il peut supprimer, dater ou rendre privées **ses propres photos seulement**. Ce qu'il supprime passe par ta corbeille.

### Faire le tri

L'app propose, tu décides : rien n'est supprimé tout seul.

**Doublons.** Deux listes : les mêmes images, et les photos prises à la suite. La meilleure version est mise en avant. Le tri rapide traite beaucoup de groupes d'un coup, et il reste toujours au moins une photo par groupe.

<p align="center"><img src="docs/doublons.jpg" width="820" alt="Doublons"><br><em>Doublons</em></p>

**Photos ratées.** Noires, unies (un doigt, une poche) ou floues. Les favoris ne sont jamais proposés. Page à activer dans Réglages, Affichage.

<p align="center"><img src="docs/ratees.jpg" width="820" alt="Photos ratées"><br><em>Photos ratées</em></p>

**Dater les scans.** Les vieilles photos numérisées qui se suivent et se ressemblent sont réunies. Choisis une année, ou l'âge d'une personne : tout le groupe est daté. Page à activer aussi.

<p align="center"><img src="docs/scans.jpg" width="820" alt="Dater les scans"><br><em>Dater les scans</em></p>

**Corriger une date.** Pour une photo ou une sélection, avec le jour, le mois ou seulement l'année. Le fichier n'est pas modifié, sauf si tu actives l'écriture dans les fichiers.

**À trier.** Ajoute des photos avec le bouton « + » en choisissant « Décider plus tard », ou dépose-les dans le dossier `Photos/A trier` de ton espace personnel : toi seul les vois, et elles ne rejoignent la photothèque qu'après ta réponse.

<p align="center"><img src="docs/a-trier.jpg" width="820" alt="À trier"><br><em>À trier</em></p>

**Corbeille.** Une photo supprimée y attend et peut être remise à sa place. Elle n'est effacée qu'à ta demande, ou après 30 jours si tu actives l'option.

### Albums et souvenirs

**Albums.** Crée les tiens et ajoute des photos depuis n'importe quelle page, sans copier les fichiers. Les **événements** sont tirés du nom de tes dossiers : `2024-08 Vacances` devient « Vacances ».

<p align="center"><img src="docs/albums.jpg" width="820" alt="Albums et événements"><br><em>Albums et événements</em></p>

**Albums intelligents.** Choisis des critères : personne, animal, tag, lieu, pays, objet, événement, années, photos, vidéos ou favoris. Les photos qui correspondent y entrent toutes seules, les nouvelles aussi. Tu peux en créer un depuis un filtre, et le partager.

**Souvenirs du jour.** Les photos prises à la même date les autres années, sur la page d'accueil.

**Diaporama.** En plein écran, de 3 à 12 secondes par photo, depuis la photothèque ou tes souvenirs.

**Statistiques.** Photos et vidéos par année, mois par mois et par jour de la semaine, personnes, lieux et objets les plus présents, place occupée par format. Un clic ouvre les photos concernées. Tout est calculé dans l'app, sur les photos visibles seulement : ni les privées, ni celles à vérifier, ni la corbeille.

**Téléchargement.** L'original d'une photo, ou une archive `.zip` pour une sélection ou un album.

### Regarder et personnaliser

**Affichage.** Thème clair, sombre ou automatique, six couleurs, mosaïque ou grille, taille et espacement des vignettes, coins droits ou arrondis, filtre des portraits, fond animé, page d'ouverture au choix.

**Tous les écrans.** Dans le navigateur, sur ordinateur, tablette et téléphone. Rien à installer sur les appareils.

<p align="center"><img src="docs/tel-accueil.jpg" width="200" alt="Sur téléphone"> <img src="docs/tel-albums.jpg" width="200" alt="Sur téléphone"> <img src="docs/tel-personne.jpg" width="200" alt="Sur téléphone"> <img src="docs/tel-photo.jpg" width="200" alt="Sur téléphone"><br><em>Sur téléphone</em></p>

**Aperçus gardés sur l'appareil.** Pour un affichage plus rapide. Les photos privées ou à vérifier n'y sont jamais gardées.

### Sur la télévision

Coupé au départ : Réglages, Télévision.

**À la télécommande.** Photos, albums, personnes, lieux, animaux, objets, tags, vidéos et favoris, en grand. Ouvre `https://<ton-nas>/SyPhotos/tv.html` sur l'écran, ou installe l'application Android TV, facultative.

**Diaporama et souvenirs.** Un album, une personne, un lieu, les souvenirs du jour ou des photos au hasard, de 5 secondes à 1 minute par photo.

**Tous les écrans.** La même photo au même moment sur plusieurs écrans connectés avec le même compte.

**Application Android TV.** Elle ajoute un écran de veille et lit les vidéos avec le lecteur de l'appareil. Au premier lancement, elle demande l'adresse de ton NAS. Hors de la maison, elle exige une connexion chiffrée (`https`). Une domotique peut l'ouvrir avec `syphotos://souvenirs`, `diaporama`, `favoris`, `direct` ou `photos`.

**Vidéos allégées.** En option : le NAS prépare une copie en 1080p des vidéos trop lourdes pour le Wi-Fi, et des anciens formats (AVI, WMV). Les originaux ne changent pas. Il faut le paquet Synology « Advanced Media Extensions », et l'analyse activée pour les vidéos HEVC des iPhone. Avec un compte réservé aux écrans, il faut aussi un volume Btrfs.

**Ce qui n'y paraît jamais.** Les photos privées, à vérifier, à la corbeille, cachées à un proche ou rangées dans un espace personnel. Une photo pas encore contrôlée attend.

> Crée un compte DSM réservé à la télévision, sans droit d'administration, et ouvre-lui la photothèque dans Partage. Ton propre mot de passe n'est alors jamais tapé sur l'écran.

### Téléphones et fichiers

**Ajouter depuis l'app.** Le bouton « + », ou un glisser-déposer sur ordinateur. Pour chaque envoi, tu choisis : **pour tous**, **privées** ou **décider plus tard**. Les photos s'affichent aussitôt, puis le NAS les range. Les fichiers envoyés restent aussi dans `Photos/A trier`.

**Nouveautés en direct.** Les photos ajoutées apparaissent dans l'app ouverte, sans la recharger ni perdre ta place.

**Analyse en direct.** Dans Réglages, Analyse, un radar montre la photo en cours et les dernières passées, avec l'avancement, le temps restant et ce qui a été trouvé. Une photo privée, à vérifier ou pas encore contrôlée y reste sous un cadenas. Les fichiers illisibles sont listés, à réessayer ou à écarter.

**L'envoi reste celui de Synology.** L'app Synology Photos continue d'envoyer tes photos. SyPhotos peut ensuite les copier dans la photothèque commune, par année et par mois, puis vider le dossier du téléphone après relecture de chaque copie. Les photos à vérifier attendent ta réponse.

**Tags et dates dans les fichiers.** Pour que d'autres logiciels les lisent, l'app peut les écrire dans les JPEG, sans recompresser l'image. Chaque original est gardé et tout peut être remis comme avant.

**Nom des fichiers.** Ne pas y toucher, une convention prête à l'emploi ou la tienne : voir [plus bas](#nom-des-fichiers).

### Surveiller le NAS

**État du NAS.** Disques, protection contre une panne, place libre, photo la plus récente de chaque téléphone et tâches de l'app, relus toutes les 15 minutes. En cas de problème, un bandeau dans l'app et une notification DSM, une seule fois. Pratique quand un téléphone n'envoie plus rien depuis 7, 14 ou 30 jours.

<p align="center"><img src="docs/etat.jpg" width="820" alt="État du NAS"><br><em>État du NAS</em></p>

**Version.** La version installée et les nouveautés de chaque mise à jour, dans le menu de ton compte.

**Sauvegarde de tes réponses.** Noms, tags, dates et albums sont copiés chaque jour sur le NAS, avec retour en arrière possible. Cela ne sauvegarde pas tes photos : garde une copie ailleurs, par exemple avec Hyper Backup.

**Analyse à ton rythme.** Tout le temps, la nuit, le matin ou le soir, avec une puissance légère, normale ou maximale. Elle s'arrête et reprend où elle en était.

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
| Partage par lien | Ouvre à un invité les photos choisies, par une adresse publique que tu règles toi-même |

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

### Aller plus vite avec ton ordinateur

Si ton NAS est lent, ton ordinateur peut faire l'analyse à sa place, avec son **processeur** ou sa **carte graphique**. C'est facultatif, sous Windows, Mac ou Linux. L'app le propose quand le NAS en a encore pour plus de deux heures, et te guide dans Réglages, Analyse.

1. Active SSH dans DSM : Panneau de configuration, Terminal et SNMP. Ton compte doit être administrateur.
2. Installe Python si besoin (3.13 conseillé sous Windows).
3. Télécharge l'outil depuis l'app : il est déjà réglé pour ton NAS.
4. Colle la commande affichée dans PowerShell ou dans le Terminal. La première fois, l'outil demande ton accord pour télécharger ses bibliothèques, environ 150 Mo (3 Go avec une carte NVIDIA sous Linux).
5. Quand c'est fini, coupe SSH.

- **Carte graphique** : NVIDIA, AMD ou Intel sous Windows (DirectML), NVIDIA sous Linux, puce Apple sur Mac. Chaque modèle est essayé au démarrage. La carte n'est gardée que si elle est plus rapide et donne le même résultat ; sinon le processeur prend le relais.
- **Mêmes modèles, mêmes résultats** que sur le NAS. Pendant ce temps, le NAS n'analyse pas en double et continue le reste.
- **Tu peux arrêter quand tu veux** : ce qui est fait est gardé.
- **Vie privée** : les aperçus passent du NAS à ton ordinateur, chiffrés par SSH, et n'y sont pas gardés. Ton mot de passe est demandé par SSH, l'outil ne le voit pas.
- **N'ouvre jamais le port SSH sur ta box.** Reste sur le même réseau que le NAS.
- Pour tout retirer de l'ordinateur, lance la même commande avec `--effacer`.

Le NAS doit quand même avoir un processeur 64 bits : c'est lui qui range les résultats et regroupe les visages.

## Installation

Ni SSH, ni ligne de commande, ni droits root. SSH ne sert que si tu choisis l'[aide de ton ordinateur](#aller-plus-vite-avec-ton-ordinateur).

1. Dans DSM, active le service d'accueil des utilisateurs : Panneau de configuration, Utilisateur et groupe, Avancé.
2. Télécharge le fichier `.spk` depuis la page [Releases](../../releases).
3. Centre de paquets, **Installation manuelle**, choisis le fichier. DSM prévient que l'éditeur n'est pas vérifié : c'est le cas de tout paquet hors du catalogue de Synology.
4. Ouvre SyPhotos avec un compte administrateur. L'assistant demande tes dossiers et tes options.
5. L'assistant donne une commande à coller dans le **Planificateur de tâches**, à lancer toutes les 15 minutes avec ton compte.

<p align="center"><img src="docs/assistant.jpg" width="820" alt="Assistant de premier lancement"><br><em>L'assistant de premier lancement</em></p>

Adresse directe : `https://<ton-nas>/SyPhotos/`

**Android TV** (facultatif) : télécharge `SyPhotosTV.apk` depuis la page [Releases](../../releases), ouvre-le sur la télévision et autorise l'installation. Tape ensuite l'adresse du NAS, par exemple `192.168.1.10`. QuickConnect et les certificats non reconnus ne conviennent pas.

**Désinstaller** : Centre de paquets, SyPhotos, Désinstaller, puis supprime la tâche planifiée. Si tu utilises les liens, coupe d'abord l'option et attends une minute, pour que leurs copies soient effacées. Tes photos ne bougent pas. Le dossier `SyPhotos` de ton espace personnel reste : il contient ta corbeille, tes photos privées et les originaux gardés. Regarde dedans avant de l'effacer.

## Questions fréquentes

**Mes photos de `home/Photos` n'apparaissent pas.** C'est normal : Synology Photos a deux emplacements, l'espace partagé (`photo`) et l'espace personnel de chaque compte (`home/Photos`). SyPhotos ne suit que le premier au départ. Ouvre Réglages, Installation, « Dossiers, comptes et modèles », puis active **Mon espace personnel**. Tes photos restent à leur place et apparaissent après un prochain passage, toutes les 15 minutes.

**Et l'espace personnel des autres comptes ?** Il n'est pas lu. Seul celui du compte qui a installé SyPhotos peut être affiché, et il n'est jamais montré aux autres. SyPhotos peut en revanche copier vers `photo` ce que leurs téléphones envoient, si tu actives cette option avec leur accord.

**Comment donner un accès à quelqu'un ?**

1. Crée-lui un compte dans DSM, sans droit d'administration. Famille ou non, c'est pareil.
2. Dans Réglages, Partage, choisis ce qu'il voit : les photos où une personne apparaît, ou toute la photothèque.
3. Regarde le résultat avec **Voir comme**, puis donne ton feu vert.
4. Il ouvre `https://<ton-nas>/SyPhotos/` avec son compte.

Pour montrer seulement quelques photos, sélectionne-les et choisis « Partager ou cacher… ». La personne ne veut pas de compte ? Regarde le [partage par lien](#partager-par-lien-sans-compte).

**Comment mettre à jour ?** Une fois par jour, ton NAS regarde sur GitHub si une nouvelle version existe. Si c'est le cas, il télécharge le paquet et contrôle son empreinte, puis l'app te la propose. Clique sur ton compte, puis sur la version en bas du menu, et choisis **Mettre à jour**. Rien ne s'installe sans ton accord, et il faut un compte administrateur de DSM. Si DSM refuse, l'app te donne le paquet et la marche à suivre dans le Centre de paquets. Les versions 0.4.0 et plus anciennes n'ont pas ce bouton : installe la suivante à la main une dernière fois.

## Vie privée

- Toute l'analyse se fait chez toi : sur le NAS, ou sur ton ordinateur si tu le choisis. Aucune photo, aucun nom, aucune statistique n'est envoyée sur Internet.
- Seule exception, coupée au départ et décidée par toi : les photos que tu mets dans un [lien](#partager-par-lien-sans-compte). Elles sont chiffrées sur ton NAS et déchiffrées chez ton invité. Si tu choisis Tailscale, elles passent par ses relais, qui ne peuvent pas les lire. Aucune trace des visites n'est gardée par SyPhotos.
- La clé d'un lien reste sur ton NAS tant qu'il est actif. Elle est effacée à l'arrêt, et n'est jamais copiée dans les sauvegardes de tes réponses.
- Internet sert seulement à télécharger les bibliothèques, les modèles et la liste des villes, depuis PyPI, GitHub, Hugging Face et GeoNames, et à chercher les mises à jour sur GitHub une fois par jour. Cette recherche n'envoie rien sur toi ni sur tes photos ; elle se coupe dans Réglages, Installation.
- Les données (`homes/<toi>/SyPhotos`) ne sont lisibles que par toi et les administrateurs du NAS.
- Regrouper des visages crée des données biométriques. Pour un usage hors du cadre familial, renseigne-toi sur la loi.

## Limites connues

- Interface en français seulement pour l'instant.
- Le contrôle des photos intimes se trompe parfois, dans les deux sens. Regarde l'aperçu « Voir comme » avant d'ouvrir un accès.
- Les seuils du modèle OpenCV pour les visages sont prudents et n'ont pas été mesurés sur de vraies photothèques.
- Sans Btrfs, un proche peut voir toute la photothèque ou rien.
- Un fichier déplacé ou renommé par SyPhotos peut sortir des albums de Synology Photos.
- Certaines vidéos anciennes (AVI, WMV) ne se lisent pas dans le navigateur.
- La préparation des vidéos allégées a été essayée sur un Mac, pas encore sur un vrai NAS.
- L'aide de l'ordinateur a été essayée sur un Mac, avec un NAS simulé et des images fabriquées. Windows, Linux, les cartes NVIDIA, AMD et Intel et une vraie connexion SSH vers un NAS n'ont pas encore été essayés.
- Le parcours avec Tailscale suit sa documentation, mais n'a pas encore été essayé sur un vrai NAS. Funnel est encore en bêta chez Tailscale.
- Le partage par lien a été essayé sur un Mac, avec de vrais navigateurs et des attaques simulées, pas encore sur un NAS avec cette version publique. Il n'a pas été audité par un spécialiste.
- L'application Android TV a été essayée sur un appareil virtuel, pas encore sur une vraie télévision.

## Contribuer

Tout le monde est bienvenu, même sans savoir programmer. Un essai sur ton modèle de NAS, une traduction ou un problème bien décrit aident beaucoup. Chaque proposition est relue avant d'être acceptée. Voir [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

Code sous licence [MIT](LICENSE). Modèles et données : [LICENCES-TIERCES.md](LICENCES-TIERCES.md). Noms des villes : [GeoNames](https://www.geonames.org/), CC BY 4.0.

Projet indépendant, **non affilié à Synology ni à Anthropic**. Synology, DSM et Synology Photos sont des marques de Synology Inc.
