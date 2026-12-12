# External audio and map review

The proposed sources are being inspected separately from the community game changes. No external audio has been added to a public community release by this review.

## City of Devision / City of Division

The supplied installer identifies itself as City Of Division. Its SHA-256 is `628da0f8ac6f494ee1faa578b6c961ab16cb19bb43d23f96a0000dc859913f29`. It was listed with an Inno Setup extractor; the installer and game were not executed.

The installer contains 2,542 files, including 2,335 sound entries. Weapon filenames cover firing variations, distant effects, handling, empty weapons and reloading. Two extracted sample files, `ak47fire1.bin` and `ak47reload.bin`, begin with the custom `CSG1` header. Playable audio and conversion have not yet been verified. No asset licence or credits document was identified in the installer file list.

The supplied [AudioGames forum thread](https://forum.audiogames.net/topic/61223/what-is-the-official-city-of-division-download-link/) is a lead about the project takeover. The requester clarified that it does not itself explain asset reuse permission. The forum could not be fetched through the available text readers during this review. The [current public game page](https://blindgames.eu/jeux/city-of-division.html) describes its development and takeover but does not state an asset reuse licence.

The requester recognises sounds from free libraries, including Freesound. Treat this as a useful provenance lead, not an asset-by-asset source attribution. Match reusable original recordings and retain their required credits before public bundling.

## CrimLife

The supplied [public site](https://crimlife-6ccd1.web.app/) describes a city map, port, venues and news/radio features. Its [privacy page](https://crimlife-6ccd1.web.app/privacy-policy.html) concerns account and game data; it does not specify an audio or map reuse licence.

The requester reports that audio was generated with Suno and MusicGPT. This is requester-supplied background, not an independently verified asset provenance record or a reuse statement from the game's maintainers. No account, login, private game database or player data was accessed.

Original areas inspired by general city functions can be designed within Puerto Bravo. Copying a recording or map requires a separately documented source decision; availability on a public page and the generation method alone do not establish that decision.

## Original recording alternatives reviewed on 2026-12-12

These are candidate sources, not additions to this release. No recordings from these pages have been downloaded, auditioned or mixed during this review.

- [SnakeF8's SECOND Authentic Gun Sounds Pack](https://f8studios.itch.io/snakes-second-authentic-gun-sounds-pack): creator-recorded firearms, including pistol, rifle and shotgun shots and handling. The author explicitly permits commercial use without mandatory credit. In the page's comments, the author explicitly calls the pack public domain and accepts the CC0 description. The original page provides the download and this permission discussion. Retain that evidence and voluntary credit when selecting recordings.
- [Heckler & Koch G3 by areniporgen](https://freesound.org/people/areniporgen/sounds/712577/): the original recording page identifies outdoor semi-automatic and automatic fire and explicitly applies CC0. The original download requires a Freesound account.
- [Taurus G2c Misc. Foley by NoonerBear](https://freesound.org/people/NoonerBear/sounds/589844/): owner-recorded magazine, reload and handling effects, explicitly CC0 on the original page. The original download requires a Freesound account.

Selection still requires listening, appropriate trimming, level matching and native playback checks. A suitable licence does not itself establish that a recording fits the game's timing, spatial cues or existing mix. Keep source URLs, author names, licence evidence and transformation records with any assets eventually bundled.
