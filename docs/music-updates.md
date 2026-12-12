undefined
## Private replacements in player folders

Put a replacement beside its original in a `player` subfolder, keeping the **same filename and extension**:

- `data/musica/exploracion/player/exploracion_1.mp3` replaces `data/musica/exploracion/exploracion_1.mp3`.
- `data/radio/player/latina.mp3` replaces `data/radio/latina.mp3`.

The replacement plays in place of that one track. Other bundled tracks continue normally, and no duplicate track or station is added. Station and track identities still come from the original names. Unmatched files in `player` do not become extra tracks; ordinary additions continue to use the existing direct-folder rules. My music also accepts same-name replacements under `data/radio/mi_musica/player`.

Keep the original files in place. They provide the playlist entries and can still receive normal updates. Restart after adding or removing regular replacements; My music rescans when retuned. Remove your replacement yourself to hear the original again. Supported formats and native duration, normalization and streaming behavior are unchanged.

Every directory named `player` inside either music root is private, including nested directories and non-audio files. Core updates, signed components, Replace, automatic updates, restart installation, recovery and rollback must leave these directories intact. Incoming component archives or deletion lists that target them are rejected before installation. Release packaging excludes their contents. These protections apply to Windows path casing as well.

The three update choices and their defaults are unchanged. They continue to govern originals **outside** `player`; choosing Replace never grants permission to replace private tracks. The signed `musica.zip` component remains available on GitHub.
