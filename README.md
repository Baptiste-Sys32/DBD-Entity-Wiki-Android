<p align="center">
  <img src="the-entity-wiki/android/app/src/main/res/mipmap-xxxhdpi/ic_launcher_round.png" width="96" alt="The Entity's Wiki app icon: a puzzle globe held by the Entity's claws">
</p>

<h1 align="center">The Entity's Wiki</h1>

<p align="center">
  A Dead by Daylight wiki for Android that works with no connection.<br>
  <a href="https://entity-wiki.pages.dev/">Web version</a> · <a href="https://github.com/Baptiste-Sys32/DBD-Entity-Wiki-Website">Website repo</a> · <a href="the-entity-wiki/content/changelog.json">Changelog</a>
</p>

| Home | Killer page | Perk page | Map callouts |
| :---: | :---: | :---: | :---: |
| <img src="docs/screenshots/home.webp" width="200" alt="Home screen with search and the list of wiki sections"> | <img src="docs/screenshots/killer.webp" width="200" alt="The Terrifier's page with portrait, speed, terror radius and add-ons"> | <img src="docs/screenshots/perk.webp" width="200" alt="Scourge Hook: Pain Resonance with its effect, matching perks and a notes field"> | <img src="docs/screenshots/map.webp" width="200" alt="Coal Tower seen from above, with clock positions and landmarks"> |
| **Cosmetics** | **Build Lab** | **Chaos Shuffle** | **Worldle** |
| <img src="docs/screenshots/cosmetics.webp" width="200" alt="Killer cosmetics grouped by rarity"> | <img src="docs/screenshots/builds.webp" width="200" alt="Preset builds that can be cloned"> | <img src="docs/screenshots/shuffle.webp" width="200" alt="A random Survivor loadout"> | <img src="docs/screenshots/worldle.webp" width="200" alt="Three killer guesses compared with the answer"> |

## What's inside

The data is at game version 10.3.2, plus the 17 December 2026 balance changes. All of it, images included, ships with the app.

| | |
| --- | --- |
| Killers | 45, with power, speed, terror radius, add-ons, lore and guides |
| Survivors | 55, with teachable perks and lore |
| Perks | 327, in the current wording or the older one |
| Items and add-ons | 1,071 |
| Offerings | 125 |
| Cosmetics | 4,515, plus 122 character swaps |
| Realms | 21, with overhead layouts for every map |
| Timeline | 53 releases, from June 2016 to Terrifier |
| Achievements | 295 to tick off |

## What you can do with it

**Look things up**
- Search everything from one box. `random:huntress` gives you two random Huntress add-ons, and `random:medkit` gives you a med-kit with add-ons.
- Compare up to four perks side by side.
- Write your own notes on killers, perks and maps.
- Read the community tier lists, builds and guides. Links to videos and source pages are the part that needs a connection.

**Plan and play**
- Save builds in the Build Lab, start from a preset, and share a build as text a friend can import.
- Roll a full loadout in Chaos Shuffle. Shaking the phone works too. Mark the characters you own and it only picks from those.
- Work out the Bloodpoints left to reach a prestige level.

**Keep track**
- Log matches with the character, build and map, then see how each one performs.
- Track achievements, your roster and your own challenges.
- Play the daily Worldle. It has five modes: Classic, Emoji, Survivor Perk, Killer Perk and Teachables.

Builds, matches and notes stay on your phone, with no account. If you have Google backup on, Android includes them in it. You can also save a backup file from Settings and load it on another phone.

## How it's built

The interface is one React file, [`web/index.html`](the-entity-wiki/web/index.html). [Capacitor](https://capacitorjs.com/) puts it in an Android app. Two small Java plugins do what a web page can't: [one](the-entity-wiki/android/app/src/main/java/com/theentity/wiki/CosmeticsAssetPackPlugin.java) loads the cosmetic images from a separate Play asset pack, and [the other](the-entity-wiki/android/app/src/main/java/com/theentity/wiki/BackupFilePlugin.java) saves backups through Android's own file screen.

Game data goes to the [website](https://github.com/Baptiste-Sys32/DBD-Entity-Wiki-Website) first and is copied here once it is live. Every push then checks the data, compares it with the website, and tests offline use, saved data and Back navigation in Chrome.

| Folder | Contents |
| --- | --- |
| `the-entity-wiki/content/` | Game data as JSON |
| `the-entity-wiki/web/` | Interface, images and generated data files |
| `the-entity-wiki/android/` | Android project |
| `the-entity-wiki/scripts/` | Data sync, build and test scripts |
| `api/` | Scraper and raw data |
| `assets/` | Default portraits and older map layouts |

## Build it

You need Node 22 and Android Studio. The app runs on Android 7.0 and later.

```bash
cd the-entity-wiki
npm ci
npm run build:web      # builds dist/
npm run sync           # copies dist/ into the Android project
npm run android:open   # opens it in Android Studio
```

Run the debug version from there. Release builds need your own signing key, set in `android/app/release-signing.properties`.

## Credits

- [Hens333](https://hens333.com) for the map layouts, drawn by Lethia and diesermerlin
- [Otzdarva](https://otzdarva.com) for community builds and add-on tier lists
- [Dead by Daylight Wiki](https://deadbydaylight.wiki.gg) and [dbd.tricky.lol](https://dbd.tricky.lol) for game data and images
- The Steam community for map layout guides

## Contact

Found a wrong number or a bug? [Open an issue](https://github.com/Baptiste-Sys32/DBD-Entity-Wiki-Android/issues), or write to `hexplosions_happen` on Discord.

## License

Made by Baptiste Deparday. The code is under [PolyForm Noncommercial 1.0.0](LICENSE): you can use and change it, but not commercially, and the [notice](NOTICE) has to stay.

This is an unofficial fan project, built with love for the game. Dead by Daylight, its characters, logos and art belong to Behaviour Interactive and their respective owners.
