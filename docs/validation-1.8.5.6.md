# Community 1.8.5.6 validation

These focused Windows runs exercise the game's native systems. Counts overlap between suites and must not be added as unique tests. They are not evidence of a player performing the actions manually or of a local installation.

| Scope | Passing focused evidence |
| --- | --- |
| Initial childhood phone, family and affection repairs, before the annual-activity revision | [Run 48964732492](https://github.com/bashue1984/PuertoBravo/actions/runs/48964732492): 351 focused checks, 29 architecture/schema checks, seven broken-code controls detected |
| Playable prequel prison | [Run 48966176040](https://github.com/bashue1984/PuertoBravo/actions/runs/48966176040): 121 native checks, 27 architecture checks, two broken-code controls detected |
| Mines without an available vehicle | [Run 48965510122](https://github.com/bashue1984/PuertoBravo/actions/runs/48965510122): 83 native checks; five old-behavior cases detected |
| Fire and explosion attribution | [Run 48965775167](https://github.com/bashue1984/PuertoBravo/actions/runs/48965775167): 68 native checks; two old-behavior cases detected |
| Listening-device lifecycle | [Run 48965473716](https://github.com/bashue1984/PuertoBravo/actions/runs/48965473716): 117 native checks; four regression controls detected |
| Remote following and phone playback | [Run 48965892666](https://github.com/bashue1984/PuertoBravo/actions/runs/48965892666): 94 native checks; the old off-map pause was detected |
| Automatic pickup and NPC loot | [Run 48966860295](https://github.com/bashue1984/PuertoBravo/actions/runs/48966860295): 144 native checks; three regression controls detected |
| Explicit D takeoff and engine audio | [Run 48966874969](https://github.com/bashue1984/PuertoBravo/actions/runs/48966874969): 199 native checks; the old Up-takeoff behavior was detected |
| Optional vehicle compass controls | [Run 48966983157](https://github.com/bashue1984/PuertoBravo/actions/runs/48966983157): 117 native checks, including English help, audio, GPS and chauffeur behavior |
| Player hygiene and eating/drinking | [Run 48967580114](https://github.com/bashue1984/PuertoBravo/actions/runs/48967580114): 103 native checks; two regression controls detected |
| Stress sources and NPC crime attitudes | [Run 48967819509](https://github.com/bashue1984/PuertoBravo/actions/runs/48967819509): 121 native and 67 editor checks; one pre-existing editor skip; two mutation groups detected |
| English Options and Cheats F1 | [Run 48965191599](https://github.com/bashue1984/PuertoBravo/actions/runs/48965191599): 465 native Options rows and the then-current 157 cheat definitions; missing/replaced catalog controls detected |
| Candidate acceptance wiring | [Run 48967871904](https://github.com/bashue1984/PuertoBravo/actions/runs/48967871904): three native helper/negative-control checks and 90 receipt acceptance/rejection cases |
| F1 catalog expectations without a pre-generated English catalog | [Run 48970612668](https://github.com/bashue1984/PuertoBravo/actions/runs/48970612668): 466 Options rows, 168 cheat definitions, three wrapper checks and four missing/replaced translation controls |
| Childhood and prison menu help | [Run 48970976355](https://github.com/bashue1984/PuertoBravo/actions/runs/48970976355): 31 native cases, 29 architecture/menu-help checks and a missing-help control |
| Inherited food and adult collector sales | [Run 48970967705](https://github.com/bashue1984/PuertoBravo/actions/runs/48970967705): 119 native checks, 27 architecture checks and a control detecting lost inherited food |
| Component catalog ancestry and local translations | [Run 48971298670](https://github.com/bashue1984/PuertoBravo/actions/runs/48971298670): 121 native checks, 27 architecture checks and two controls detecting unsafe unknown-base rewrites |
| Repeated skill courses | [Run 48972026222](https://github.com/bashue1984/PuertoBravo/actions/runs/48972026222): 71 native checks, 27 architecture checks and four controls detecting the old daily block |
| Cold controller and stress imports | [Run 48972307982](https://github.com/bashue1984/PuertoBravo/actions/runs/48972307982): seven fresh-process import orders, 66 native checks, 27 architecture checks and two regression controls |
| Controller translations and F1 coverage | [Run 48972339789](https://github.com/bashue1984/PuertoBravo/actions/runs/48972339789): seven selected controller checks including seven-language probes, 466 Options rows and 168 cheat definitions |
| Phone Missions after abandonment and completion | [Run 48973153552](https://github.com/bashue1984/PuertoBravo/actions/runs/48973153552): 16 Spanish and 12 English native checks, 27 architecture checks and one stale-callback regression control |
| Independent annual childhood activities, End turn and opening waits | [Run 48974270908](https://github.com/bashue1984/PuertoBravo/actions/runs/48974270908): 355 native checks and 27 architecture checks; [run 48974623868](https://github.com/bashue1984/PuertoBravo/actions/runs/48974623868) detects removed receipts and an incorrect one-day End turn |
| Final translated documentation and native generated key tables | [Run 48974170619](https://github.com/bashue1984/PuertoBravo/actions/runs/48974170619): 33 documentation/language checks, 27 architecture checks, four generated language tables and three broken-content/link controls |
| Running and swimming reserves and actual fitness | [Run 48974213276](https://github.com/bashue1984/PuertoBravo/actions/runs/48974213276): 53 native checks, 34 architecture/cold-import checks and strict English coverage; [swim/running controls](https://github.com/bashue1984/PuertoBravo/actions/runs/48974558498) and [fitness control](https://github.com/bashue1984/PuertoBravo/actions/runs/48974860786) detected four, one and four deliberate failures respectively |
| Current flight-control documentation assertions | [Run 48978237647](https://github.com/bashue1984/PuertoBravo/actions/runs/48978237647): 34 native documentation/language checks and a control detecting incorrect D/A behavior; no runtime or documentation changes |
| Exact elderly-care mood effects | [Run 48979574473](https://github.com/bashue1984/PuertoBravo/actions/runs/48979574473): 27 architecture checks, 30 native care checks with no skips, and controls detecting removal of either the care bonus or midnight normalization; no runtime changes |

Some focused physical-reserve runs stopped on a diagnostic-output matcher after their native checks passed. Later control-only runs corrected the matcher without changing the verified runtime or tests.

The final combined release is additionally gated by architecture/lint, native strict English catalog generation, all-six-language cheat coverage and a deliberately missing translation, the full eligible unit suite, selected native gameplay suites, and updater/recovery tests. The gameplay list includes every new repair test file and the updated legacy flight and cooking suites.

Only after those gates pass may the workflow compile the executable, run its 62-check frozen gameplay acceptance and voice check, verify the package and publish the manual release. The release receipt and Actions run identify the exact accepted commit and package hashes. Focused source runs alone do not count as compiled acceptance.

## Practical limits

- The 1,095-day prison progression is checked through the native clock with unrelated expensive world handlers isolated. Representative prison entry, movement, activities, save/load, interruptions and release use native frames. This is not three years of manual play.
- We did not reproduce direct lethal damage from the stress subsystem. The protection removes the harmful stress consequences that actually exist; it does not prevent unrelated deaths.
- Remote following advances only the actual bugged mission route. It does not simulate every NPC in an unloaded town.
- Body hygiene does not erase blood/mud clothing evidence. Automatic pickup preserves real callbacks and required deliveries rather than inventing their rewards.
- The author’s 1.8.6 package and 1.8.7 development source were reviewed, not merged wholesale. The official base remains 1.8.5.
- The exact reported mission-phone crash was not reproduced. Tests verify safe empty/stale mission entries, abandonment, save/reload and planted-bug completion paths.
- One combined run observed an elderly-care final mood two points below the expected total. It did not recur across 20 explicit random seeds or five complete care-file runs. The care bonus code is unchanged; the integration test observes the exact native care gain and midnight normalization separately, retaining the actual clock, fees, supplies, needs and exit checks. The original two-point difference remains unexplained.
- No local game installation is performed by these GitHub checks. The manual release does not activate a new signed automatic-update feed.
