# Next-update implementation checkpoint

The branch contains the next combined community update. It is not a new downloadable build; the published baseline remains 1.8.6.1. Work and validation use GitHub; no local installation is claimed.

## Implemented source

- Cross-era remote town, property and management labels identify Present day or 1929 / Past era. Physical counterparts remain a separate implementation.
- Four independent movement preferences cover walking, grounded vehicles, swimming/water travel and flight. Cardinal travel uses the latest genuine direction press, native costs, preserved speed on perpendicular changes and braking before reversal.
- Update attempts use isolated preparation directories, native package/owner verification and a durable completion receipt. Cleanup follows verified successful startup; unknown or failed recovery copies remain protected.
- Manual shop shifts support Backspace, world-time customer patience, guarded nested menus and one clock/pay settlement.
- Ordinary spirit possession controls the canonical NPC, preserving its finite equipment, health and money. Native death or release transfers remaining belongings once; source player resources and cheats remain separate.
- Core membership uses stable identity, voluntary eligibility, mutual protection, native shared needs/ammunition, protected social plans, passive spirit accompaniment, voluntary gifts and spirit/reincarnation. Historical counterpart coverage includes both ancestor genders and rejects self-recruitment.
- The current checkpoint extends core loyalty and enabled protection through ordinary gang jobs, loans, wages, heists, off-map risks and consent-preserving relationship outcomes. Recycled roster IDs cannot inherit membership.
- Paco's Groceries and Sorrentino's Bakery now have distinct data-defined solid floor plans, physical shelf orders and native counter payment, canonical staff persistence and native customer entrance/exit routes. The bakery is a dependent extension of the New Calder mod; base-only data remain independent. Scoped schema and transaction/collision fault controls are included. Newly admitted NPC customers now walk to the counter before native payment. Broader building plans and complete vehicle journeys remain in progress.
- Ordinary possessed bodies can enter supported nearby public customer interiors on foot, with their own pose, finite equipment and permissions. Save/load preserves the source and host separately; stale scene callbacks cannot control either body. Ordinary hosts can now drive nearby free ground cars through shared native physics while keeping source resources separate. Motorcycles, water/air/rail controllers, hidden-actor entry and service-wallet adapters remain pending.

- Canonical core gang bodies and possessions now survive native recall, departure, vehicle loans and retirement from a gang job. An absent retired member keeps their original map and position. Reused roster numbers cannot take the member's identity. Whole-gang dissolution and count reduction now preserve the same bodies through a checked group transaction. Core custody keeps the real person and possessions even when the optional detention interface is off; ordinary fees and release dates remain.
- Manual possessed ground-car ignition uses the existing native fuel and damaged-engine checks; automatic entry retains the native startup rules and delay. Pending keyless starts use world time and persist through saves; leaving cancels the start without supplying a key.

The next gate declares 69 suites, including the new roster, custody, explicit robbery-selection and historical bakery cases, together with the existing native heist and detention suites.

Details: [movement](movement-controls.md), [updater](background-updates.md), [core gang](core-gang.md), [possession interiors](possession-interiors.md).

## Validation evidence

| Tested commit / Windows run | Observed outcome |
| --- | --- |
| `42dc39c13b2153b2af3e64d0f38d3b92f8a033af` / [49087924093](https://github.com/bashue1984/PuertoBravo/actions/runs/49087924093) | Architecture and strict English passed. 796 native passes, no failures, one pre-existing expected failure. Era-label, movement, updater and shift fault controls passed. The last possession mutation was ineffective because a separate input filter still protected the transition; the helper now mutates that actual filter. |
| `3c822872cbedf728c2df311f3850e9a2cfb7644c` / [49089182394](https://github.com/bashue1984/PuertoBravo/actions/runs/49089182394) | Syntax passed; architecture found one undocumented core spirit event. Native tests were correctly skipped. The exact event payload is now documented. |
| `4b5caa7f7c28fae24a01def28e33bd79416b4eec` / [49089501440](https://github.com/bashue1984/PuertoBravo/actions/runs/49089501440) | Architecture and strict English passed. 926 native passes, three failures and one pre-existing expected failure. Both historical-partner genders passed. Two spirit fixtures accessed an uninitialized native equipment dictionary; they now use its real accessor. A stale gift menu left a pending offer after control changed; cancellation is now bound to that exact offer. |

The new loyalty/risk/interior checkpoint at `c0b4dfebd2df0ebe89e5340967209f81cbae7df0` passed 26 architecture checks but exceeded the existing function-scope import allowance by one in [run 49090775359](https://github.com/bashue1984/PuertoBravo/actions/runs/49090775359). The new lifecycle module reference is now imported at module scope. Native tests were correctly skipped and await the repaired run. Source edits after a listed commit are not covered by that run. Automated native tests are distinct from physical manual play.

The repaired architecture gate at `e65538064cd50a5b86ca06aa4820b66d7ee41056` passed architecture and strict English. [Run 49091276520](https://github.com/bashue1984/PuertoBravo/actions/runs/49091276520) then recorded **1,118 native passes, 21 failures and one pre-existing expected failure**: 13 grocery-menu lookups expecting the generic room label instead of the native grocery label, six disabled-cheat risk fixtures, one changing-market loan expectation and one list/set fixture mismatch. The next checkpoint repairs these causes while retaining their assertions and adds actual NPC combat, counter and ground-car acceptance. Its results are not covered by that earlier run.

The checkpoint at `984a147836127c5264e4a2fdfb1bae6d3ff0d57c`, [run 49092828512](https://github.com/bashue1984/PuertoBravo/actions/runs/49092828512), passed syntax but stopped while loading architecture tests: eager vehicle/NPC imports reached `compra.Tienda` before `sistemas.Local` existed. Native tests were skipped. Explicit runtime dependency loaders now break that real cycle, and repeated imports of the existing vehicle class have been consolidated without increasing architecture limits.

At `48fde8917836a773c6df0c194890a5fa0e1dce0b`, [run 49093352172](https://github.com/bashue1984/PuertoBravo/actions/runs/49093352172), architecture and strict English passed. The 63 selected native suites recorded **1,326 passes, 10 failures and one pre-existing expected failure**. Core combat, gifts, both historical-partner genders, possession controls, possession interiors and the 29 possessed-car cases passed. Five driverless-vehicle failures exposed a possession query treating `None` as the active body; both queries now reject absent actors. One cached grocery scene retained its dead cashier pointer; entry now reconciles canonical staff. The other cases were a disabled-cheat clock fixture, two customer exits checked while still at the doorway, and an older robbery fixture bypassing the required explicit selection. Repairs retain the real movement, finite-money and identity assertions. The expanded gate below must pass before these source changes are considered verified.

At `b3fe416d02a85e819505c67208514e4943a035a4`, [run 49095956665](https://github.com/bashue1984/PuertoBravo/actions/runs/49095956665), syntax and all 27 architecture checks passed. Strict English found one missing catalogue entry for the new mod's author name, `Puerto Bravo Community`; it is now explicitly preserved as a proper name. The native job was skipped until that catalogue repair.

The expected failure is the existing stock-data editor report recorded in `esquemas_errores_conocidos.json`; new schema sections still require their own passing validation.

## Remaining combined-update work

The [research plan](next-update-research.md) records the dependencies. Populated shops, connected NPC customer/staff/vehicle journeys, possession vehicle/water/air adapters and physical cross-era premises are still in progress. The new actual-NPC combat adapters share enabled return/rob-before-damage, contact kills and map-wide range; finite spare weapons can be given voluntarily. These and possessed-car controls await native acceptance. Core roster recall/retirement restoration is implemented and awaiting its native gate; whole-gang dissolution and custody handling are implemented and awaiting the same gate. Religious factions remain in the separately reserved follow-up.

Tests use fresh games. Old personal saves are not needed; release packages exclude saves. Native save/load behavior is still tested. Publication remains one combined update after implementations and required checks pass; source checkpoints are not separate releases.
