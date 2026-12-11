# Permanent community build and music dependencies

The verified migration [run 48803560078](https://github.com/bashue1984/PuertoBravo/actions/runs/48803560078) completed on 2026-12-11 from `de8eba41733e3bf9960242ac11847dd04d1d3e22`. All three jobs passed, including 27 architecture and 113 focused checks. Separate review and negative controls covered invalid signatures, stale canonical downloads, interrupted renames and rollback. No local files or game installations were changed.

## Build seed

The maintained builder downloads [phonon-model-q8-f5b769a942dab2a3.zip](https://github.com/bashue1984/PuertoBravo/releases/download/cheats-stable/phonon-model-q8-f5b769a942dab2a3.zip), stable asset 865785971: 95185031 bytes, SHA-256 `afd3e8d2421e21b59764a08fc068101cf396926da3c4ebbdf43f19d0e13b3329`. The extracted model is 95164192 bytes, SHA-256 `f5b769a942dab2a36c174522241e232d1421e6c9b0cb805d11094f5d9c888286`.

Only the original model, its complete `data/phonon/LICENCIA.txt` and `MODEL_SOURCE.json` are present. Licence size is 19619 bytes, SHA-256 `984d0d8290418559f125b5bfb503082abe5f185f322ad80f3da9245034b2e441`, original Git blob `2a02fb7332caa826c4938cc344ca8d7aca732afb`. Model/licence bytes are unchanged. Provenance records the authenticated 1.8.5.3 source archive (asset 865318996; source `d9916d0242ed58125866e5c4771d886964a0a0a6`; 887704004 bytes; SHA-256 `6cd20dd24972a2b994b0dbe754e6dd3c50c6be883bf6555b5281b79841784e1e`). That is historical attribution; the maintained builder no longer downloads that release.

## Music and radio

The exact existing archives now live under `cheats-stable`:

| File | Stable asset | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| PuertoBravo-cheats-v1.8.5.1-musica.zip | 865784629 | 121810536 | `b3dd06dd91abae76df62e7e6bb15c7a2dba537a73bcb8fe978fb5d45ed3ec088` |
| PuertoBravo-cheats-v1.8.5.1-radio.zip | 865785485 | 51077352 | `49b74799698f545dd8a7c58a62ca8fab52dba7ff7d9546ca9e78d8800bedd220` |

Both component URL fields point to those verified stable copies. IDs, component version 1, filenames, sizes, hashes and music bytes are unchanged. The established signing key was reused; native signature and canonical public bytes passed. Existing local music preservation/replacement choices still apply; this URL-only change does not force a music replacement.

Canonical `componentes.json` is asset 865786680, 1821 bytes, SHA-256 `aa3ccfeb639412c308859ac15e3843e8e31f02870852583d2f4ba64701d2eb05`. Original asset 863045927 remains `componentes-backup-bf5973baa312c1b7.json`, 1829 bytes, SHA-256 `bf5973baa312c1b70e4f854e143b84c9d90cf3218b1fef8abd25e6ce74685880`. The current game manifest, community manifest and all unrelated stable assets retained their exact identities and bytes. The migration helper and fixed configuration remain in the historical [migration commit](https://github.com/bashue1984/PuertoBravo/commit/de8eba41733e3bf9960242ac11847dd04d1d3e22). The tested manifest-transport fixture blob was `a349c03d7dee5a45824cd0dac472d7cd27d6fa0d`; an earlier note mislabeled the publisher fixture as that file.

## Evidence and cleanup boundary

Preparation receipt SHA-256: `d9ccff8a0d17924fbccfaca0ac2493dc122fab25c704565d4e6c9482f01ac1dc`. Migration result artifact 16531887364: 714 bytes, SHA-256 `1f5512c43a3b91d7839a729fcaf37870d39092b817011af846dc205ce23b6e72`. API and unauthenticated canonical downloads verified all three immutable archives before the component feed switched.

Preserve the stable release and these dependencies during game-release cleanup. Delete no predecessor until all dependent publication and activation jobs finish and the new canonical game manifest is verified. Historical signing backups retain their original URLs; once their referenced game/music releases are removed, those backups are audit evidence rather than working recovery feeds. Git history and tags remain. A fresh candidate must still prove the permanent seed download and compiled runtime before old build inputs are removed.
