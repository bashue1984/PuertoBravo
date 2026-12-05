# Music updates and local tracks

PuertoBravo cheats accepts ambient music and radio components only from its own signed release channel. Signed languages, voices, documentation, sound effects and mods may also come from the author's official channels.

Options → Updates has a separate choice for `data/musica` and `data/radio`:

- **Preserve everything** is the default. The folder is not downloaded, updated or repaired, and a skipped component is not marked as installed.
- **Update while keeping local changes** updates unchanged published files and adds new files. Edited tracks and private additions stay in place. Conflicting incoming files are kept under `data/actualizacion/componentes_conflictos`.
- **Replace managed files, with a backup** replaces or removes files previously recorded as belonging to a published package. Earlier copies go under `data/actualizacion/musica_respaldo`. Unknown local files, including collisions with newly introduced names, stay private. No folder is cleared recursively.

`data/radio/mi_musica` is always private. No component may write or delete inside it. These rules also apply to automatic component updates and batches that close the game to update voices. A prepared batch rechecks the actual installation's saved choices before applying; if a folder's choice changed, it skips that folder. Restart after a music update to rescan the regular station and ambient lists.

Program-update ZIPs for this release omit music and radio content so an older installed updater cannot overwrite local music before learning these choices. First-install packages and signed music components must use explicitly reviewed release inputs. Installed player music is never an input for public packaging.

The `MUSIC_REFERENCE.txt` file in each folder describes the filenames and formats recognized by the game. These are reference documents, not playlist configuration files.

The music volume also controls recorded music in workshops, lessons, concerts and clubs, including music heard through a doorway. Speech, news, horns and separate location cues retain their existing volume controls. The jazz-club ambience mixes music, crowd noise and glasses in one recording, so muting that recording also mutes those embedded background sounds.
