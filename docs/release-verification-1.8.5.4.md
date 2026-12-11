# Release verification: 1.8.5.4

This record distinguishes source checks, compiled checks, publication and activation. Local installation is not claimed; the player manages local files.

## Source and executable

Source: `e0d53a9b5e657c2b1d8d7c52926fb4b091f652dc`.
Candidate and release run: [48789738835](https://github.com/bashue1984/PuertoBravo/actions/runs/48789738835), attempt 1.

The final source gates passed 2,093 checks: 27 architecture, 1,485 unit, 486 gameplay and 95 updater checks. Five existing skips were reported. The Windows executable then passed all 38 required compiled smoke checks and the frozen voice check.

The earlier source candidate stopped before compilation on nineteen outdated test assumptions. The repair retained native food-menu requirements and replaced incomplete location doubles with native locations; no gameplay behavior was weakened. Focused verification passed 27 architecture and 73 affected tests before the final source gates.

Candidate artifact 16527086466 contains 953,962,916 bytes; SHA-256 `b486eb284bda3cd5b3be1d803ca4cd99ca183d74e46d8a218d0d244cbf60d2ec`.

## Prepared packages

| Package | Actions artifact | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| Windows x64 | 16527057354 | 1675952236 | `c20225070a69992d7f5d848211a01a0cc3cee550fc652b6037189427524899e5` |
| Portable | 16528125892 | 1851413108 | `bb944ff21c4cee261925c8a7a1804c2915ed0c604ca6831bdb30eb13f0b618f8` |
| Source | 16525954738 | 887805266 | `f9eaf6979961dd1d07a12ecb4541e94f4e14a427da2e0a3bad745c2d905b2887` |
| Original receipt | 16526733483 | 2584149 | `2180d02fe2151f1a44a5d765866e1d1455b9d7091459afa07ec33a7ef5ce04e6` |

Publication and automatic-update activation are still being verified; this draft records only completed source, executable and packaging checks.
