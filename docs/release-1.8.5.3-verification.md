# Community 1.8.5.3 verification

Published release: [Puerto Bravo cheats 1.8.5.3](https://github.com/bashue1984/PuertoBravo/releases/tag/cheats-v1.8.5.3).

Source and immutable tag: `d9916d0242ed58125866e5c4771d886964a0a0a6`. The candidate and preparation belong to [run 48777018595](https://github.com/bashue1984/PuertoBravo/actions/runs/48777018595), attempt 1. Its source gates passed 1,790 checks with five known skips; the actual compiled game passed all 28 smoke checks and the frozen voice check. These are automated results, not physical play or local installation.

The first publication stopped with a ValueError and left an unpublished draft. Its old log did not identify the exact failing operation. Publisher-only attempt 2 reused the exact prepared artifacts, verified their downloaded bytes, and published release 478134911 at 12:38:15 UTC on 11 December 2026. Latest and tag identity were independently read back.

| Package | Release asset | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| PuertoBravo-cheats-v1.8.5.3-portable.zip | 865285667 | 1851235752 | `380deeef145db319e853a7fff9ee58ed1f73055cc38806bbda76a4bd64b18390` |
| PuertoBravo-cheats-v1.8.5.3-source.zip | 865318996 | 887704004 | `6cd20dd24972a2b994b0dbe754e6dd3c50c6be883bf6555b5281b79841784e1e` |
| PuertoBravo-cheats-v1.8.5.3-windows-x64.zip | 865268550 | 1675775744 | `54ef763ce69d35197aa44ed6ac5dffe76d52ffaeb282803364239c72e5f76ea9` |
| release-receipt.json | 865340849 | 2580533 | `a3d0f6bb70c417d8053950c189b784fc5bcf5ea175330c4eebe29e194dbbd8f9` |

Signed automatic updates were enabled by [run 48785008138](https://github.com/bashue1984/PuertoBravo/actions/runs/48785008138), activation source `0b43f1dbabe644987803eaebaa001125e324410c`. The helper separately authenticated candidate attempt 1 and publication attempt 2, verified all four published files again, verified the signed manifest and the exact canonical public download, then updated the release's visible status.

The stable `version.json` asset is 865368543, 2,777 bytes, SHA-256 `d7097bc77f041cfa8b202a299f70b0d7f57a1e42b0da35f22272bd17d5953662`; versioned manifest asset 865368340 has identical bytes. The previous manifest remains asset 864914102 under `version-backup-1.8.5.2-b7e07da4b67f150c.json`. The existing 1.8.5.1 backup, `componentes.json` and `comunidad.json` retain their identities and hashes. The established signing key is unchanged.

The public activation receipt is artifact 16523141078, 558 bytes, SHA-256 `a41de6af4a93ab00ee68b401e2a4c1646c00dfcd4be6c7d6ae141c7d6de7fa3f`. Final readback confirmed the four package/receipt hashes remained unchanged and the tag still identifies the tested source. All publication and activation jobs completed. Local installation remains the player's separate action.
