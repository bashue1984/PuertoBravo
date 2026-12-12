# Upstream review: 12 December 2026

The latest published upstream package is [1.8.6](https://github.com/hxebolax/PuertoBravo/releases/tag/v1.8.6), published 11 December 2026. Its tag resolves to b1cda596969c685ee1b0a86905c169ebe12ce5fe.

The author's main branch now declares version 1.8.7 at fce490342792fc6d5052aec47babd7b9fe83a6d0. No public 1.8.7 release was listed when checked. [Development changelog](https://github.com/hxebolax/PuertoBravo/blob/fce490342792fc6d5052aec47babd7b9fe83a6d0/data/docs/novedades_en.html).

Community 1.8.5.6 still declares official base 1.8.5. This review is not a claim that 1.8.6 or 1.8.7 has been integrated or tested with our additions.

Relevant overlap to resolve in the next upstream integration:

- Vehicle tuning and upgrades now persist across more native storage paths. Compare with our adjustment, real-market conversion, flight, water and occupied-vehicle protection rules. Upstream adds an all-owned-vehicles upgrade action.
- The new price browser and market formula must coexist with our explicit real-world money-conversion values; do not silently substitute one for the other.
- Boat and aircraft GPS controls have newer steering and route recovery. Preserve our airborne non-native vehicles, explicit D takeoff, and optional cardinal vehicle controls.
- Upstream succession now preserves sibling relationships and supports choosing who continues. Our requested automatic adult-heir and saved-profile New Game Plus routes must remain available. Relevant source checks include test_211_heredero_familia.py.
- Upstream 1.8.6 already fixes 19 mixed-language F1 help blocks and crowded fire audio. Our corresponding help repairs have independent native-menu regression coverage; avoid duplicate options or patches.
- Language components now declare compatibility and versions. Retain our community catalog keys, user edits and music policy while comparing the new compatibility checks.
- Roads, funerals, markets and other new features are upstream content for a deliberate integration. They are not silently enabled through a component update.

The source comparison between the 1.8.6 tag and the inspected main commit contained 52 commits and reached the API's 300-file response limit. This is a targeted overlap review, not a complete merge audit. No upstream executable, asset payload or component was installed locally.
