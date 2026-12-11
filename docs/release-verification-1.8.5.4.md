# Release verification: 1.8.5.4

This record distinguishes source checks, compiled checks, publication and activation. Local installation is not claimed; the player manages local files.

## Source and executable

Source: `e0d53a9b5e657c2b1d8d7c52926fb4b091f652dc`.
Candidate and release run: [48789738835](https://github.com/bashue1984/PuertoBravo/actions/runs/48789738835), attempt 1.

The final source gates passed 2,093 checks: 27 architecture, 1,485 unit, 486 gameplay and 95 updater checks. Five existing skips were reported. The compiled Windows runtime passed all 38 required smoke checks, and the separate frozen-executable voice check passed.

The earlier source candidate stopped before compilation on nineteen outdated test assumptions. The repair retained native food-menu requirements and replaced incomplete location doubles with native locations; no gameplay behavior was weakened. Focused verification passed 27 architecture and 73 affected tests before the final source gates.

Candidate artifact 16527086466 contains 953,962,916 bytes; SHA-256 `b486eb284bda3cd5b3be1d803ca4cd99ca183d74e46d8a218d0d244cbf60d2ec`.

## Prepared packages

| Package | Actions artifact | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| Windows x64 | 16527057354 | 1675952236 | `c20225070a69992d7f5d848211a01a0cc3cee550fc652b6037189427524899e5` |
| Portable | 16528125892 | 1851413108 | `bb944ff21c4cee261925c8a7a1804c2915ed0c604ca6831bdb30eb13f0b618f8` |
| Source | 16525954738 | 887805266 | `f9eaf6979961dd1d07a12ecb4541e94f4e14a427da2e0a3bad745c2d905b2887` |
| Original receipt | 16526733483 | 2584149 | `2180d02fe2151f1a44a5d765866e1d1455b9d7091459afa07ec33a7ef5ce04e6` |

## Public release

[Release 478267942](https://github.com/bashue1984/PuertoBravo/releases/tag/cheats-v1.8.5.4) was published on 2026-12-11 at 14:22 UTC. The tag resolves directly to the source above. Publisher job 150019467140 completed successfully after downloading and hashing every uploaded file; metadata was independently rechecked. Windows asset 865602980, portable asset 865646881, source asset 865696878 and receipt asset 865721408 match the prepared lengths and hashes above.

## Signed automatic updates

[Activation run 48801963214](https://github.com/bashue1984/PuertoBravo/actions/runs/48801963214), attempt 1, completed successfully from `18bcdbdbf155f03447663573910d72dab6d40659`. The existing signing key was reused. The exact canonical public `cheats-stable/version.json` bytes and native signature passed verification, and the visible release status confirms automatic updates.

Canonical manifest asset 865748763 and versioned manifest asset 865748469 each contain 3,165 bytes, SHA-256 `a6011284282406128d6bbc3166609adbe3dcc31aef84bf0bb732a22139276474`. The original 1.8.5.3 manifest asset 865368543 remains `version-backup-1.8.5.3-d7097bc77f041cfa.json`, 2,777 bytes, SHA-256 `d7097bc77f041cfa8b202a299f70b0d7f57a1e42b0da35f22272bd17d5953662`. This corrects the extra trailing character in the earlier draft backup-name description; the helper always used the actual first sixteen hash characters.

Both older backups and the component/community manifests retained their exact identities and bytes during activation. Activation receipt artifact 16533255274 contains 558 bytes, SHA-256 `aafa80291c4bfa392d1ec0639fb2a9679b5d582a4d9433e74cc079beae011b09`. Subsequent dependency migrations have their own verification records. No local installation or physical player-session test is claimed.
