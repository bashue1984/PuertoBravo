# Upstream review for Puerto Bravo 1.8.7

Héctor published [1.8.7](https://github.com/hxebolax/PuertoBravo/releases/tag/v1.8.7) on 14 December 2026. The release tag resolves to `2550d60e2ffb1533e3cc34013c841c692419b203`. [Compare with 1.8.6](https://github.com/hxebolax/PuertoBravo/compare/v1.8.6...v1.8.7). The public community build remains 1.8.6.1. No upstream package has been installed by this review.

The comparison spans 217 commits and the GitHub file list stops at 300. Comparing the module trees by file hash found 265 changed game modules, 114 test files and 31 game data files. Of these, 118 game modules, 22 tests and seven data files already differed in both directions at the community checkpoint `26f80901`. Recompute before merging.

## Community integration in progress

The development branch has integrated selected changes for workshop tuning and persistence, electric vehicles, bus audio, family and successor choices, and Places categories. The community controls for vehicle travel, battery cheats, family continuity and prison access have their own tests. Five new vehicle sounds and all seven replacement guides are in the branch.

Outstanding work includes the rest of the market, staff and stock changes, route and freight behaviours, race records, online and mod compatibility, and checking components and release packaging. The list below records the original review scope. It is not a claim that all 410 changed files have been merged.

## Integration order

1. Reconcile the changed data, tests and editor support for electric vehicles, bus doors, driving records, market stock and workshop tuning. Verify the new tuning fields through parking, garage storage, saved games and historical crossings. Keep the separate player conversion prices.
2. Check street approach, GPS recovery and the full Places list against the community's seated entrances, road stops, physical shop navigation, mission transfers and prison restrictions. Check route recovery for ships and non-native flying vehicles as well as aircraft.
3. Retain both the upstream management calls and business crowds and the local price and opening-hour choices. Reconcile native store queues with the community's physical customers. Exercise held stock, redirected staff, instalments, independent owners, market receipts and warehouse delivery.
4. Verify family continuity, sibling and successor selection, age controls, spirit progression, both calendars and no-heir outcomes. Keep the adult-heir and hospital paths with the appropriate game settings.
5. Check the upstream mod and server contracts separately from offline changes. Review the new hearse work, roadside visits, campaign data, town controls and race records with their native tests. Update in-game documentation and translated menus alongside the integrated features.
6. Keep the community updater, signature verification, account boundaries, user music folders and local settings intact. Check component changes separately. Never publish an official binary as a community release.

The complete 1.8.7 integration, component comparison, release tests and packaged game checks are still outstanding.
