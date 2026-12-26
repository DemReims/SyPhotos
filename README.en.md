<p align="center"><img src="icones/icon_256.png" width="96" alt=""></p>
<h1 align="center">SyPhotos</h1>
<p align="center">A fuller photo library for your Synology NAS. Free, open source, and everything stays at home.<br><a href="README.md">Version française</a></p>

![Library](docs/phototheque.jpg)

*Every picture on this page is generated: no real photos.*

SyPhotos was **created with the help of [Claude](https://claude.com) to go beyond the limits of the native** Synology Photos app. You keep uploading with Synology's own tool; SyPhotos reads the same folders and adds a fuller interface and advanced features.

> [!WARNING]
> **First release, treat it as a beta.** The engine and the app are tested on generated pictures, but this package has not been installed on a real NAS yet. Keep a backup of your photos somewhere other than the NAS, and start without the options that touch your files.

## All features

[Find](#find-your-photos) · [Intimate and private photos](#intimate-and-private-photos) · [Family](#share-with-family) · [Clean-up](#clean-up) · [Albums and memories](#albums-and-memories) · [Display](#view-and-customise) · [Phones and files](#phones-and-files) · [NAS health](#watch-over-the-nas)

Every page can be hidden and every type of analysis turned off. Your answers are stored on the NAS and follow you on all your devices.

### Find your photos

**Library.** All your photos and videos by day, month or year, with a timeline on the right to jump to a period. Search understands events, places, objects, tags, months and years.

**People.** The NAS finds faces and groups the ones that look alike. Name someone once and the name applies to their other photos. When unsure, it asks "Is this Camille?": answer yes, no or skip. **Quick check** shows all the faces suggested for one person at once. You can fix a misplaced face, merge two groups or hide someone. If you enter a birth date, nobody is recognised in a photo taken before it.

**A person's page.** Birth date and age, first and last photo, closest people, next birthday and family links: enter "child" or "partner" and the app works out grandparents, cousins and in-laws. **Over the years** plays one portrait per year.

**Pets.** The NAS finds animals and groups photos of the same companion, which you can name. Two animals of the same breed may be mixed up; a few clicks fix it.

**Objects and scenes.** Nearly 300 words are recognised without any labelling: beach, cake, bike, Christmas tree, document… Add your own, and remove a photo that does not belong. The words are in French for now.

**Places.** Positions stored in your photos become towns and countries, shown as a list or on a map. Everything is worked out locally: no position is sent anywhere. Places can be renamed, for example "Grandma's".

**Tags.** Those from Synology Photos are imported. Add tags to one photo or a whole selection, rename, merge or delete them. Recognised people become automatic tags.

**Combined filters.** Mix people, objects, place, years and type. For example: Camille and Léo, at the beach, in Nice, between 2019 and 2021.

**Favourites and videos.** A heart puts a photo in Favourites, separate for each account. Videos have their own page, and Live Photos stay attached to their picture.

![People](docs/personnes.jpg)

### Intimate and private photos

**What it is for.** A family library sometimes holds photos nobody else should see. SyPhotos looks for them and lets you decide before anything is shared.

**À vérifier (to review).** The NAS checks photos and videos locally. Those that look intimate leave the library and wait for your answer: **keep private** or **not intimate**. Answer photo by photo, by moment (pictures taken together) or in bulk. Previews can be blurred if someone is looking at your screen. There are three levels of caution: the higher, the more photos to review. The check can also be turned off.

**Privées (private).** The photos you keep to yourself, whether they were flagged or you picked them in the library. They leave the library, people, albums, memories and slideshow. The page shows them blurred on every visit, and you can put them back at any time.

**Where the files are.** By default they do not move: photos are hidden in SyPhotos but still visible in DSM to anyone with access to the folder. An option moves them to your personal space, out of the shared folder.

**What family sees.** Private photos and those awaiting review are never shown to a relative, and the filter is then at its most cautious level whatever your setting. Relatives can also withdraw their own photos from the shared library.

> No detection is perfect: some photos get through, others are flagged by mistake. Always check the preview before opening access.

### Share with family

**Three choices per NAS account**: nothing (default), photos in which one person appears (plus the ones they uploaded), or the whole library. Everyone signs in with their own DSM account.

**Nothing opens by surprise.** Access requires the intimate-photo check to be finished, unless you turned detection or analysis off, and then your go-ahead. The NAS re-reads what would be shown and keeps access closed if anything looks wrong. You can close everything at once.

**View as.** Shows the app as a relative will see it, without saving anything.

**Shared albums.** Share a single album with the accounts you choose: without other access, that is all they see.

**What a relative can do.** Browse, keep their own favourites and settings, name a face that has no name yet. They can delete, date or make private **their own photos only**. What they delete goes through your bin.

### Clean up

The app suggests, you decide: nothing is deleted on its own.

**Duplicates.** Two lists: identical pictures, and shots taken in a burst. The best version is highlighted. Quick sorting handles many groups at once, and at least one photo per group always remains.

**Failed shots.** Black, blank (a finger, a pocket) or blurry. Favourites are never suggested. Turn this page on in the display settings.

**Date your scans.** Old scanned photos that follow each other and look alike are grouped. Pick a year, or someone's age, and the whole group is dated. This page is also off by default.

**Fix a date.** For one photo or a selection, with a day, a month or just a year. The file is not changed unless you turn on writing to files.

**À trier (to sort).** Drop photos into `Photos/A trier` in your personal space: only you see them, and they join the library only after you answer.

**Bin.** A deleted photo waits there and can be put back where it was. It is erased only when you ask, or after 30 days if you turn that option on.

### Albums and memories

**Albums.** Create your own and add photos from any page, without copying files. **Events** come from your folder names: `2024-08 Holidays` becomes "Holidays".

**Memories of the day.** Photos taken on the same date in other years, on the home page.

**Slideshow.** Full screen, 3 to 12 seconds per photo, from the library or your memories.

**Download.** The original of one photo, or a `.zip` archive for a selection or an album.

### View and customise

**Display.** Light, dark or automatic theme, six colours, mosaic or grid, thumbnail size and spacing, square or rounded corners, portrait filter, animated background, choice of opening page.

**Every screen.** In the browser, on computer, tablet and phone. Nothing to install on your devices.

**Previews kept on the device.** For faster display. Private photos and those awaiting review are never kept.

### Phones and files

**Uploading stays with Synology.** The Synology Photos app keeps sending your photos. SyPhotos can then copy them into the shared library, by year and month, and empty the phone folder after re-reading every copy. Photos to review wait for your answer.

**Tags and dates in files.** So that other software can read them, the app can write them into JPEG files without recompressing the picture. Every original is kept and everything can be restored.

**File names.** Leave them alone, use a ready-made convention or build your own: see [below](#everything-is-optional).

### Watch over the NAS

**NAS health.** Drives, protection against a drive failure, free space, the latest photo from each phone and the app's tasks, read every 15 minutes. If something is wrong, you get a banner in the app and one DSM notification. Handy when a phone has sent nothing for 7, 14 or 30 days.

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

## Install

No SSH, no command line, no root.

1. In DSM, enable the user home service: Control Panel, User & Group, Advanced.
2. Download the `.spk` file from [Releases](../../releases).
3. Package Center, **Manual Install**, pick the file. DSM warns that the publisher is unverified, as for any package outside Synology's catalogue.
4. Open SyPhotos with an administrator account and follow the setup page.
5. Paste the command it gives you into **Task Scheduler**, every 15 minutes, run as your own account.

**Uninstall** from Package Center, then delete the scheduled task. Your photos are untouched. The `SyPhotos` folder in your home remains: it holds the app's bin, private photos and kept originals, so look inside before deleting it.

## Privacy

All analysis runs on the NAS. No photo, name or statistic is sent anywhere. The internet is only used to download libraries, models and the city list from PyPI, GitHub, Hugging Face and GeoNames. Grouping faces creates biometric data: check your local law for anything beyond family use.

## Known limits

- The interface is in French only for now. Translations are very welcome.
- The intimate-photo check makes mistakes both ways. Preview before opening access.
- Face thresholds for the OpenCV model are cautious and were not measured on real libraries.
- Without Btrfs, a relative can see the whole library or nothing.
- Files moved or renamed by SyPhotos may drop out of Synology Photos albums.
- Some old videos (AVI, WMV) do not play in the browser.

## Contributing and licence

See [CONTRIBUTING.md](CONTRIBUTING.md). Code under [MIT](LICENSE); models and data in [LICENCES-TIERCES.md](LICENCES-TIERCES.md). City names: [GeoNames](https://www.geonames.org/), CC BY 4.0.

Independent project, **not affiliated with Synology or Anthropic**. Synology, DSM and Synology Photos are trademarks of Synology Inc.
