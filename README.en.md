<p align="center"><img src="icones/icon_256.png" width="96" alt=""></p>
<h1 align="center">SyPhotos</h1>
<p align="center">A fuller photo library for your Synology NAS. Free, open source, and everything stays at home.<br><a href="README.md">Version française</a></p>

![Library](docs/phototheque.jpg)

*Demo: this family does not exist. The people were created by an AI, landscapes and pets are free photos from [StockSnap](https://stocksnap.io), and names, dates and places are made up. The interface is in French for now. [Credits](LICENCES-TIERCES.md#images-de-la-présentation--pictures-on-the-project-page)*

**In short**

- **Find** a photo by person, pet, object, place, tag or date.
- **Protect** intimate photos before sharing anything with family.
- **Tidy up**: duplicates, failed shots, undated scans, file names.
- **Keep everything at home**: analysis runs on your NAS, with no subscription and no account.

> [!TIP]
> **Everyone can contribute.** An idea, a problem, a translation, a test on your NAS or some code: [share it here](../../issues/new/choose), no programming needed. [How to contribute](CONTRIBUTING.md)

SyPhotos was **created with the help of [Claude](https://claude.com) to go beyond the limits of the native** Synology Photos app. You keep uploading with Synology's own tool; SyPhotos reads the same folders and adds a fuller interface and advanced features.

> [!WARNING]
> **Early release, treat it as a beta.** The engine and the app are tested on generated pictures. A first successful install on a real NAS was reported (DSM 7.4), but not every feature was tried there. Changes are listed in [NOUVEAUTES.md](NOUVEAUTES.md). Keep a backup of your photos somewhere other than the NAS, and start without the options that touch your files.

## All features

[Find](#find-your-photos) · [Intimate and private photos](#intimate-and-private-photos) · [Family](#share-with-family) · [Link](#share-by-link-no-account-needed) · [Clean-up](#clean-up) · [Albums and memories](#albums-and-memories) · [Display](#view-and-customise) · [Phones and files](#phones-and-files) · [NAS health](#watch-over-the-nas)

Every page can be hidden and every type of analysis turned off. Your answers are stored on the NAS and follow you on all your devices.

### Find your photos

**Library.** All your photos and videos by day, month or year, with a timeline on the right to jump to a period. Search understands events, places, objects, tags, months and years.

**People.** The NAS finds faces and groups the ones that look alike. Name someone once and the name applies to their other photos. When unsure, it asks "Is this Camille?": answer yes, no or skip. **Quick check** shows all the faces suggested for one person at once. You can fix a misplaced face, merge two groups or hide someone. If you enter a birth date, nobody is recognised in a photo taken before it.

<p align="center"><img src="docs/questions.jpg" width="820" alt="Is this Zoé? and upcoming birthdays"><br><em>"Is this Zoé?" and upcoming birthdays</em></p>

<p align="center"><img src="docs/personnes.jpg" width="820" alt="People: portraits and family links"><br><em>People: portraits and family links</em></p>

**A person's page.** Birth date and age, first and last photo, closest people, next birthday and family links: enter "child" or "partner" and the app works out grandparents, cousins and in-laws. **Over the years** plays one portrait per year.

<p align="center"><img src="docs/fiche.jpg" width="820" alt="A person's page"><br><em>A person's page</em></p>

**Pets.** The NAS finds animals and groups photos of the same companion, which you can name. Two animals of the same breed may be mixed up; a few clicks fix it.

<p align="center"><img src="docs/animaux.jpg" width="820" alt="Pets"><br><em>Pets</em></p>

**Objects and scenes.** Nearly 300 words are recognised without any labelling: beach, cake, bike, Christmas tree, document… Add your own, and remove a photo that does not belong. The words are in French for now.

<p align="center"><img src="docs/objets.jpg" width="820" alt="Objects and scenes"><br><em>Objects and scenes</em></p>

**Places.** Positions stored in your photos become towns and countries, shown as a list or on a map. Everything is worked out locally: no position is sent anywhere. Places can be renamed, for example "Grandma's".

<p align="center"><img src="docs/carte.jpg" width="820" alt="Places on the map"><br><em>Places on the map</em></p>

**Tags.** Those from Synology Photos are imported. Add tags to one photo or a whole selection, rename, merge or delete them. Recognised people become automatic tags.

<p align="center"><img src="docs/informations.jpg" width="820" alt="An open photo with date, place, tags and faces"><br><em>An open photo with date, place, tags and faces</em></p>

**Combined filters.** Mix people, objects, place, years and type. For example: Camille and Léo, at the beach, in Nice, between 2019 and 2021.

<p align="center"><img src="docs/filtres.jpg" width="820" alt="Combined filters: here, every photo of Zoé"><br><em>Combined filters: one person, at the beach</em></p>

**Favourites and videos.** A heart puts a photo in Favourites, separate for each account. Videos have their own page, and Live Photos stay attached to their picture.

### Intimate and private photos

**What it is for.** A family library sometimes holds photos nobody else should see. SyPhotos looks for them and lets you decide before anything is shared.

**À vérifier (to review).** The NAS checks photos and videos locally. Those that look intimate leave the library and wait for your answer: **keep private** or **not intimate**. Answer photo by photo, by moment (pictures taken together) or in bulk. Previews can be blurred if someone is looking at your screen. There are three levels of caution: the higher, the more photos to review. The check can also be turned off.

<p align="center"><img src="docs/a-verifier.jpg" width="820" alt="To review (sample landscapes here)"><br><em>To review (sample landscapes here)</em></p>

**Privées (private).** The photos you keep to yourself, whether they were flagged or you picked them in the library. They leave the library, people, albums, memories and slideshow. The page shows them blurred on every visit, and you can put them back at any time.

**Lock.** Optional, in Réglages, Cet appareil. Unblurring then needs Touch ID, Face ID, Windows Hello or your DSM password, asked again after 5 idle minutes. The app must be open over https. It protects a screen left open; it does not encrypt files.

<p align="center"><img src="docs/privees.jpg" width="820" alt="Private photos, blurred on every visit"><br><em>Private photos, blurred on every visit</em></p>

**Where the files are.** By default they do not move: photos are hidden in SyPhotos but still visible in DSM to anyone with access to the folder. An option moves them to your personal space, out of the shared folder.

**What family sees.** Private photos and those awaiting review are never shown to a relative, and the filter is then at its most cautious level whatever your setting. Relatives can also withdraw their own photos from the shared library.

**It learns from your answers.** Once you have kept 60 photos private, the NAS compares each newly flagged photo with those you already judged and stops raising the usual false alarms. It starts from scratch: what it learns belongs to your NAS and never leaves it. A highly suspicious photo is always left for you to review. It only affects what family sees if you turn that on. It needs object search, and can be turned off.

> No detection is perfect: some photos get through, others are flagged by mistake. Always check the preview before opening access.

### Share with family

**Three choices per NAS account**: nothing (default), photos in which one person appears (plus the ones they uploaded), or the whole library. Everyone signs in with their own DSM account.

**Nothing opens by surprise.** Access requires the intimate-photo check to be finished, unless you turned detection or analysis off, and then your go-ahead. The NAS re-reads what would be shown and keeps access closed if anything looks wrong. You can close everything at once.

**View as.** Shows the app as a relative will see it, without saving anything.

**Share photos or an album.** Pick photos, then people: they receive an album. Without other access, that is all they see. Relatives can also share the photos they see with you or with other open accounts.

**Hide a photo from someone.** It disappears for that person, even inside an album. Everyone always keeps their own photos. A photo's details show who can see it.

<p align="center"><img src="docs/partage.jpg" width="820" alt="Sharing, account by account"><br><em>Sharing, account by account</em></p>

**Share a private photo.** Optional. In **Privées**, show a chosen photo to someone who already sees the whole library, and stop whenever you like. Relatives can do the same with theirs. The person receives a copy in their `SyPhotos/Partagé avec moi` folder; anything they saved elsewhere stays with them. Without Btrfs, that copy uses space.

**The Partages page.** Everything currently open in one place: links, account access, albums and shared private photos, each with a way to stop it.

### Share by link, no account needed

Off by default: Réglages, Partage. For showing photos to someone without an account on your NAS.

- **Approved device** (safest): the person opens the link and reads you the code on their screen, and you approve it in the app. The link then only opens on that device.
- **Secret phrase**: six random words, to be given separately from the link.

Only copies leave the NAS. Location, date and device are stripped, and the copies are encrypted (AES-256-GCM) and decrypted on the guest's device. Private, to-review, hidden or deleted photos never enter a link. Links last 1 to 90 days, can be stopped at any time, and their copies are then erased.

**What you need**: a public `https` address used only for links. The app guides you through either way.

*With Tailscale, best for beginners*: no router setting, no domain name, nothing for guests to install. Install the Synology package from [Tailscale's site](https://pkgs.tailscale.com/stable/#spks) (the Package Center one is no longer maintained), sign in, then run once, as root in Task Scheduler, the command shown in Réglages, Partage. It turns on Tailscale Funnel for the link service only. The app then shows the approval link and finds your `.ts.net` address. Traffic goes through Tailscale's relays, which cannot read it; speed is limited and the NAS name becomes public.

*With your own address*: in DSM, Control Panel, Login Portal, Advanced, **Reverse Proxy**: source HTTPS, your address, port 443; destination HTTP, `localhost`, port `28791`. Add a certificate, forward port 443 to the NAS, then enter the address in Réglages, Partage. Do not open the DSM ports (5000 and 5001).

> Opening an address to your NAS is never trivial. The link service is small and isolated: it runs as the package user, without access to your photos or keys, and refuses to open if it finds it can read them. While the option is off, it does not listen. If you are unsure, create an account for the person instead.

Analysis must be turned on. Videos need Advanced Media Extensions and are limited to 300 MB each.

**What a relative can do.** Browse, add photos, keep their own favourites and settings, name a face that has no name yet. They can delete, date or make private **their own photos only**. What they delete goes through your bin.

### Clean up

The app suggests, you decide: nothing is deleted on its own.

**Duplicates.** Two lists: identical pictures, and shots taken in a burst. The best version is highlighted. Quick sorting handles many groups at once, and at least one photo per group always remains.

<p align="center"><img src="docs/doublons.jpg" width="820" alt="Duplicates"><br><em>Duplicates</em></p>

**Failed shots.** Black, blank (a finger, a pocket) or blurry. Favourites are never suggested. Turn this page on in the display settings.

<p align="center"><img src="docs/ratees.jpg" width="820" alt="Failed shots"><br><em>Failed shots</em></p>

**Date your scans.** Old scanned photos that follow each other and look alike are grouped. Pick a year, or someone's age, and the whole group is dated. This page is also off by default.

<p align="center"><img src="docs/scans.jpg" width="820" alt="Date your scans"><br><em>Date your scans</em></p>

**Fix a date.** For one photo or a selection, with a day, a month or just a year. The file is not changed unless you turn on writing to files.

**À trier (to sort).** Add photos with the "+" button and choose to decide later, or drop them into `Photos/A trier` in your personal space: only you see them, and they join the library only after you answer.

<p align="center"><img src="docs/a-trier.jpg" width="820" alt="To sort"><br><em>To sort</em></p>

**Bin.** A deleted photo waits there and can be put back where it was. It is erased only when you ask, or after 30 days if you turn that option on.

### Albums and memories

**Albums.** Create your own and add photos from any page, without copying files. **Events** come from your folder names: `2024-08 Holidays` becomes "Holidays".

<p align="center"><img src="docs/albums.jpg" width="820" alt="Albums and events"><br><em>Albums and events</em></p>

**Smart albums.** Pick criteria: person, pet, tag, place, country, object, event, years, photos, videos or favourites. Matching photos join on their own, including new ones. Create one from a filter, and share it if you like.

**Memories of the day.** Photos taken on the same date in other years, on the home page.

**Slideshow.** Full screen, 3 to 12 seconds per photo, from the library or your memories.

**Statistics.** Photos and videos by year, month and weekday, the people, places and objects that appear most, and space used by format. Click to open the matching photos. Everything is worked out in the app from visible photos only: private photos, those awaiting review and the bin are left out.

**Download.** The original of one photo, or a `.zip` archive for a selection or an album.

### View and customise

**Display.** Light, dark or automatic theme, six colours, mosaic or grid, thumbnail size and spacing, square or rounded corners, portrait filter, animated background, choice of opening page.

**Every screen.** In the browser, on computer, tablet and phone. Nothing to install on your devices.

<p align="center"><img src="docs/tel-accueil.jpg" width="200" alt="On a phone"> <img src="docs/tel-albums.jpg" width="200" alt="On a phone"> <img src="docs/tel-personne.jpg" width="200" alt="On a phone"> <img src="docs/tel-photo.jpg" width="200" alt="On a phone"><br><em>On a phone</em></p>

**Previews kept on the device.** For faster display. Private photos and those awaiting review are never kept.

### On the TV

Off by default: Réglages, Télévision.

**With the remote.** Photos, albums, people, places, pets, objects, tags, videos and favourites. Open `https://<your-nas>/SyPhotos/tv.html` on the screen, or install the optional Android TV app.

**Slideshows and all screens.** An album, a person, today's memories or random photos, and the same photo at the same moment on every screen signed in with the same account.

**Android TV app.** It adds a screensaver and plays videos with the device's own player. It asks for your NAS address on first launch, and requires `https` outside your home network.

**Lighter videos.** Optional: the NAS prepares a 1080p copy of videos too heavy for Wi-Fi, and of old formats (AVI, WMV). Originals are untouched. Requires Synology's Advanced Media Extensions package, analysis turned on for iPhone HEVC videos, and Btrfs when the TV uses its own account.

**Never shown**: private photos, photos awaiting review, the bin, photos hidden from a relative, and personal folders. Photos not yet checked wait.

> Create a dedicated, non-administrator DSM account for the TV and give it access under Partage, so your own password is never typed on the screen.

### Phones and files

**Add from the app.** Use the "+" button, or drag and drop on a computer. For each upload you choose: **for everyone**, **private** or **decide later**. Photos show up at once, then the NAS files them. Uploaded files also stay in `Photos/A trier`.

**Live updates.** New photos appear in the open app without reloading or losing your place.

**Live analysis.** Réglages, Analyse shows a radar of the current photo and the latest ones, with progress, time left and what was found. Private, to-review or unchecked photos stay behind a padlock. Unreadable files are listed so you can retry or dismiss them.

**Uploading stays with Synology.** The Synology Photos app keeps sending your photos. SyPhotos can then copy them into the shared library, by year and month, and empty the phone folder after re-reading every copy. Photos to review wait for your answer.

**Tags and dates in files.** So that other software can read them, the app can write them into JPEG files without recompressing the picture. Every original is kept and everything can be restored.

**File names.** Leave them alone, use a ready-made convention or build your own: see [below](#everything-is-optional).

### Watch over the NAS

**NAS health.** Drives, protection against a drive failure, free space, the latest photo from each phone and the app's tasks, read every 15 minutes. If something is wrong, you get a banner in the app and one DSM notification. Handy when a phone has sent nothing for 7, 14 or 30 days.

<p align="center"><img src="docs/etat.jpg" width="820" alt="NAS health"><br><em>NAS health</em></p>

**Version.** The installed version and what changed in each update, in your account menu.

**Backup of your answers.** Names, tags, dates and albums are copied on the NAS every day, with rollback. This does not back up your photos: keep a copy elsewhere, for example with Hyper Backup.

**Analysis at your pace.** All day, at night, in the morning or in the evening, with light, normal or full power. It stops and resumes where it left off.

## Everything is optional

Out of the box, **no photo is moved, renamed or deleted**. Each action is a separate switch: copy phone uploads into `photo/YYYY/YYYY-MM`, empty the phone folder after a byte-for-byte check, move private photos out of the shared folder, write tags and dates into JPEG files (original kept), purge the bin after 30 days.

**File names**: leave them alone (default), pick a ready-made convention (`2024-08-15_14-30-05`, `20240815_143005`, `2024-08-15_IMG_1234`, `2024-08-15 14h30 Nice`, `2024-08-15 Holidays IMG_1234`), or build your own from year, month, day, hour, minute, second, place, country, event, account and original name. Only files copied from phones are renamed unless you ask for the whole library. Original names are kept and can be restored.

![File names](docs/nommage.jpg)

## Which NAS do I need?

- **DSM 7.2 or later.**
- **For analysis**: a **64-bit** Intel, AMD or ARM processor (`x86_64` or `aarch64`), 4 GB of memory recommended, about 1 GB free for the models.
- 32-bit ARM models (`armv7`) can browse the library, without analysis.
- Btrfs is recommended: it lets you share only part of the library with someone.

The first pass takes from a few hours to several days. It resumes where it stopped.

### Speed it up with your computer

If your NAS is slow, your computer can run the analysis instead, on its **processor** or **graphics card** (optional; Windows, Mac or Linux). The app suggests it when more than two hours of work remain, and guides you in Réglages, Analyse: enable SSH in DSM, install Python if needed, download the preconfigured tool, paste one command, then turn SSH off.

Windows uses DirectML (NVIDIA, AMD, Intel), Linux uses NVIDIA cards, Mac uses the Apple chip. Each model is tried at start-up and the graphics card is kept only if it is faster and gives the same result. Previews travel from the NAS to your computer inside SSH and are not kept. SSH itself asks for your password; the tool never sees it. Never open the SSH port on your router. The NAS still needs a 64-bit processor.

## Install

No SSH, no command line, no root (SSH is only for the optional help from your computer).

1. In DSM, enable the user home service: Control Panel, User & Group, Advanced.
2. Download the `.spk` file from [Releases](../../releases).
3. Package Center, **Manual Install**, pick the file. DSM warns that the publisher is unverified, as for any package outside Synology's catalogue.
4. Open SyPhotos with an administrator account and follow the setup page.
5. Paste the command it gives you into **Task Scheduler**, every 15 minutes, run as your own account.

<p align="center"><img src="docs/assistant.jpg" width="820" alt="First-run setup"><br><em>The first-run setup page</em></p>

**Android TV** (optional): download `SyPhotosTV.apk` from [Releases](../../releases), open it on the TV and allow the install, then type the NAS address, such as `192.168.1.10`. QuickConnect and untrusted certificates are not supported.

**Uninstall** from Package Center, then delete the scheduled task. If you use links, turn the option off first and wait a minute so their copies are erased. Your photos are untouched. The `SyPhotos` folder in your home remains: it holds the app's bin, private photos and kept originals, so look inside before deleting it.

## Frequently asked questions

**My `home/Photos` pictures do not show up.** That is expected: Synology Photos has a shared space (`photo`) and a personal space for each account (`home/Photos`). SyPhotos only follows the first one by default. Open Réglages, Installation, "Dossiers, comptes et modèles", then turn on **Mon espace personnel**. Photos stay where they are and appear after an upcoming run, every 15 minutes. Only the personal space of the account that installed SyPhotos can be shown, and never to others.

**How do I give someone access?** Create a DSM account for them without administrator rights, family or not. In Réglages, Partage, choose what they see, check it with **Voir comme**, then give your go-ahead. They open `https://<your-nas>/SyPhotos/` with their account. To show only a few photos, select them and choose "Partager ou cacher…".

**How do I update?** Once a day, your NAS checks GitHub for a new version. If there is one, it downloads the package and checks its fingerprint, then the app offers it: click your account, then the version at the bottom of the menu, and choose **Mettre à jour**. Nothing is installed without your go-ahead, and a DSM administrator account is needed. If DSM refuses, the app gives you the package and the manual steps. Versions up to 0.4.0 do not have this button: install the next one by hand one last time.

## Privacy

All analysis runs at home: on the NAS, or on your computer if you choose so. No photo, name or statistic is sent anywhere. The one exception, off by default, is the photos you put in a [link](#share-by-link-no-account-needed): they are encrypted on your NAS and decrypted on your guest's device, passing through Tailscale's relays if you choose that option. The internet is only used to download libraries, models and the city list from PyPI, GitHub, Hugging Face and GeoNames, and to check GitHub for updates once a day (this sends nothing about you and can be turned off in Réglages, Installation). Grouping faces creates biometric data: check your local law for anything beyond family use.

## Known limits

- Help from your computer was tested on a Mac with a simulated NAS and generated pictures. Windows, Linux, NVIDIA, AMD and Intel cards, and a real SSH connection to a NAS have not been tried yet.
- The Tailscale path follows its documentation but has not been tried on a real NAS yet. Funnel is still in beta at Tailscale.
- Sharing by link was tested on a Mac, with real browsers and simulated attacks, not yet on a NAS with this public version. It has not been audited by a specialist.
- The interface is in French only for now. Translations are very welcome.
- The intimate-photo check makes mistakes both ways. Preview before opening access.
- Face thresholds for the OpenCV model are cautious and were not measured on real libraries.
- Without Btrfs, a relative can see the whole library or nothing.
- Files moved or renamed by SyPhotos may drop out of Synology Photos albums.
- Some old videos (AVI, WMV) do not play in the browser.
- Lighter video copies were tested on a Mac, not yet on a real NAS.
- The Android TV app was tested on a virtual device, not yet on a real TV.

## Contributing and licence

Everyone is welcome, and every proposal is reviewed before it is accepted: see [CONTRIBUTING.md](CONTRIBUTING.md). Code under [MIT](LICENSE); models and data in [LICENCES-TIERCES.md](LICENCES-TIERCES.md). City names: [GeoNames](https://www.geonames.org/), CC BY 4.0.

Independent project, **not affiliated with Synology or Anthropic**. Synology, DSM and Synology Photos are trademarks of Synology Inc.
