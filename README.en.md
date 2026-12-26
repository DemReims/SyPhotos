<p align="center"><img src="icones/icon_256.png" width="96" alt=""></p>
<h1 align="center">SyPhotos</h1>
<p align="center">A fuller photo library for your Synology NAS. Free, open source, and everything stays at home.<br><a href="README.md">Version française</a></p>

![Library](docs/phototheque.jpg)

*Every picture on this page is generated: no real photos.*

SyPhotos was **created with the help of [Claude](https://claude.com) to go beyond the limits of the native** Synology Photos app. You keep uploading with Synology's own tool; SyPhotos reads the same folders and adds a fuller interface and advanced features.

> [!WARNING]
> **First release, treat it as a beta.** The engine and the app are tested on generated pictures, but this package has not been installed on a real NAS yet. Keep a backup of your photos somewhere other than the NAS, and start without the options that touch your files.

## Features

- **People**: groups faces, suggests matches, a page per person, birthdays, family links.
- **Objects, pets, places, tags**: search for "beach" or "bike" (in French for now), group photos of the same pet, a map with no outside service.
- **Clean-up**: duplicates, failed shots, undated scans, intimate photos set aside for you to decide.
- **Albums and memories**, slideshow, combined filters.
- **Family**: each NAS account only sees what you choose. Nobody gets in without your approval.
- **NAS health**: drives, free space, phones that stopped uploading.

![People](docs/personnes.jpg)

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
