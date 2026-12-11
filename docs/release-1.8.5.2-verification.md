# Community 1.8.5.2 release verification

[Version 1.8.5.2](https://github.com/bashue1984/PuertoBravo/releases/tag/cheats-v1.8.5.2) was published from source `130b5efd5367d8c4431376222f36d197ed08c8da`. Its [release run](https://github.com/bashue1984/PuertoBravo/actions/runs/48755669371) passed 1,640 source checks with zero failures and five known skips, native compilation, the frozen voice probe and 19 compiled-library smoke checks. The three packages and preparation receipt were uploaded and downloaded again to verify their exact hashes.

## Automatic-update activation

The [successful activation](https://github.com/bashue1984/PuertoBravo/actions/runs/48770461617) completed on 11 December 2026. The established community signing key was retained. The exact canonical public manifest, signed payload, previous-manifest backup and protected component assets passed verification. GitHub Latest remained the versioned 1.8.5.2 release; the packages were not rebuilt or replaced.

- Activation source: `b167760797e0bc991b682e73f86504cafd6014cc`.
- Stable manifest asset: `864914102`, 3,029 bytes.
- Stable manifest SHA-256: `b7e07da4b67f150c1e7df8a130f7154a8bc23d818492aa729340ddf635767355`.
- Original manifest retained as `version-backup-1.8.5.1-6b23bc0e4a6f8ecd.json`, asset `863046071`.
- [Success receipt](https://github.com/bashue1984/PuertoBravo/actions/runs/48770461617/artifacts/16516687187): 506 bytes, SHA-256 `f4b4852fc6ad27c0496db392934a9f9edd43d26b7533d5e8a79652337621641d`.
- Protected `componentes.json` and `comunidad.json` retained their asset IDs, hashes and modification timestamps.

An earlier guarded attempt recorded the public canonical URL serving the old manifest for its entire 30-second verification window. It restored and verified the previous channel. The final activation allowed a bounded ten-minute convergence window, with exact-byte checks throughout and independent rollback protection; 163 focused Windows tests passed before that retry. The observed response headers did not establish a cache-expiry lifetime.

## Package hashes

| Package | Bytes | SHA-256 |
| --- | ---: | --- |
| Windows x64 | 1675643802 | `fcfe4be150fe6d1aa02f6a58314cdb9eb3a802698806fd0161e8af0ef39bf5c2` |
| Portable | 1851103666 | `8519bf418cdd760244828b811376c1165e01af39a3af752f0ae65742635b8233` |
| Source | 887591629 | `9484ab1cb0a57f506e86a085c384bd16882861d6c209e141746ca7cde0bc8ad5` |
| Preparation receipt | 2579756 | `aea6c548d136c9c0815c11e20fef9268f68cde367923b9717a0eb9c41f9d970a` |

This is evidence of source validation, compiled checks, publication and update-feed activation. It is not evidence of a completed installation on the player's computer. Local installation remains player-managed.
